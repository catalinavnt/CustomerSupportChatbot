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

# Each tuple contains a case name, a question, expected facts, and sources.
ADDITIONAL_QUESTIONS = [
    (
        "Keyboard price",
        "How much does the mechanical keyboard cost?",
        [r"\b299\s*ron\b"],
        {"products.md"},
    ),
    (
        "Mouse price",
        "What is the price of the wireless mouse?",
        [r"\b199\s*ron\b"],
        {"products.md"},
    ),
    (
        "Headphones battery",
        "What is the battery life of the wireless headphones?",
        [r"\b30[\s-]+hours?\b"],
        {"products.md"},
    ),
    (
        "Keyboard connection",
        "Which connection does the mechanical keyboard use?",
        [r"\busb[\s-]?c\b"],
        {"products.md"},
    ),
    (
        "Mouse DPI",
        "Can I adjust the DPI of the wireless mouse?",
        [r"\bdpi\b", r"\b(?:adjust(?:able)?|change)\b"],
        {"products.md"},
    ),
    (
        "Return requirements",
        "What packaging and proof do I need to return a product?",
        [r"\boriginal packaging\b", r"\b(?:proof of purchase|receipt)\b"],
        {"returns.md"},
    ),
    (
        "Refund method",
        "How will I receive my refund after a return?",
        [r"\boriginal payment method\b"],
        {"returns.md"},
    ),
    (
        "Delivery within Romania",
        "How long does standard delivery take within Romania?",
        [r"\b1\s*(?:[-–—]|to)\s*3\s+(?:business|working)\s+days\b"],
        {"shipping.md"},
    ),
    (
        "Free delivery",
        "What order value qualifies for free standard delivery?",
        [r"\b(?:over|above|more than|exceed(?:s|ing)?)\s+300\s*ron\b"],
        {"shipping.md"},
    ),
    (
        "Warranty exclusions",
        "Does the warranty cover accidental damage?",
        [r"\b(?:not covered|does not cover|doesn't cover|excluded|no)\b"],
        {"warranty.md"},
    ),
]

CASES.extend(
    (name, [(question, facts, sources)])
    for name, question, facts, sources in ADDITIONAL_QUESTIONS
)

# Phrases that acknowledge the knowledge base does not contain the answer.
UNKNOWN_ANSWER = [
    r"(?:"
    r"\b(?:do not|don't) have(?: enough)? (?:information|details)\b"
    r"|\b(?:could not|couldn't|cannot|can't) find\b"
    r"|\b(?:not enough|insufficient) information\b"
    r"|\b(?:not specified|not mentioned|not listed|not provided|not available)\b"
    r"|\b(?:does not|doesn't|do not|don't) (?:specify|mention|list|provide)\b"
    r")"
]

CASES.extend([
    (
        "Unknown: delivery to Canada",
        [("How many business days does delivery to Canada take?",
          UNKNOWN_ANSWER, set(), {"shipping.md"})],
    ),
    (
        "Unknown: headphones weight",
        [("What is the exact weight in grams of the wireless headphones?",
          UNKNOWN_ANSWER, set())],
    ),
    (
        "Unknown: support hours",
        [("What time does phone support close on Sundays?",
          UNKNOWN_ANSWER, set())],
    ),
])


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

        for index, (question, facts, expected_sources, *optional_sources) in enumerate(turns, 1):
            result, seconds = ask(question, guest_session_id, conversation_id)
            conversation_id = result["conversation_id"]
            answer = result["response"]
            sources = set(result["sources"])

            missing_facts = [
                fact for fact in facts if not re.search(fact, answer, re.IGNORECASE)
            ]
            missing_sources = expected_sources - sources
            allowed_optional_sources = optional_sources[0] if optional_sources else set()
            unexpected_sources = (
                sources - allowed_optional_sources if not expected_sources else set()
            )
            ok = not missing_facts and not missing_sources and not unexpected_sources
            passed += int(ok)

            print(f"{'PASS' if ok else 'FAIL'} | {name} ({index}) | {seconds:.1f}s")
            if not ok:
                print(f"  Answer: {answer}")
                print(f"  Sources: {sorted(sources)}")
                print(f"  Missing facts: {missing_facts}")
                print(f"  Missing sources: {sorted(missing_sources)}")
                print(f"  Unexpected sources: {sorted(unexpected_sources)}")

    print(f"\n{passed}/{total} turns passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())