import json
import re
import sys
import time
from urllib.request import Request, urlopen
from uuid import uuid4

API_URL = "http://localhost:8000/chat"

# Each case starts a fresh guest conversation. The two follow-up turns share it.
CASES = [
    (
        "Product price",
        [
            ("How much do the wireless headphones cost?",
             [r"\b449\s*ron\b"], {"products.md"}),
        ],
    ),
    (
        "Returns policy",
        [
            ("How many days do I have to return a product?",
             [r"\b30[\s-]+days\b"], {"returns.md"}),
        ],
    ),
    (
        "Follow-up without repeating the product",
        [
            ("How much do the wireless headphones cost?",
             [r"\b449\s*ron\b"], {"products.md"}),
            ("And how long is their warranty?",
             [r"\b(?:24[\s-]+months?|(?:2|two)[\s-]+years?)\b"], {"warranty.md"}),
        ],
    ),
    (
        "Two facts from different documents",
        [
            ("How much do the wireless headphones cost, and how long do I have to return them?",
             [r"\b449\s*ron\b", r"\b30[\s-]+days\b"],
             {"products.md", "returns.md"}),
        ],
    ),
]


def ask(question, guest_session_id, conversation_id):
    body = {
        "message": question,
        "guest_session_id": guest_session_id,
        "conversation_id": conversation_id,
    }
    request = Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    start = time.perf_counter()
    with urlopen(request, timeout=180) as response:
        result = json.load(response)
    return result, time.perf_counter() - start


def main():
    passed = 0
    total = sum(len(turns) for _, turns in CASES)

    for name, turns in CASES:
        guest_session_id = str(uuid4())
        conversation_id = None

        for index, (question, facts, expected_sources) in enumerate(turns, 1):
            result, seconds = ask(question, guest_session_id, conversation_id)
            conversation_id = result["conversation_id"]
            answer = result["response"]
            sources = set(result["sources"])

            missing_facts = [
                fact for fact in facts if not re.search(fact, answer, re.IGNORECASE)
            ]
            missing_sources = expected_sources - sources
            ok = not missing_facts and not missing_sources
            passed += int(ok)

            print(f"{'PASS' if ok else 'FAIL'} | {name} ({index}) | {seconds:.1f}s")
            if not ok:
                print(f"  Answer: {answer}")
                print(f"  Sources: {sorted(sources)}")
                print(f"  Missing facts: {missing_facts}")
                print(f"  Missing sources: {sorted(missing_sources)}")

    print(f"\n{passed}/{total} turns passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())