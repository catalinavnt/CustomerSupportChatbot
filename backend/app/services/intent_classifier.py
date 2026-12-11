import json

from app.services.llm_service import generate_response


ALLOWED_INTENTS = {
    "knowledge",
    "order_status"
}


CLASSIFIER_SYSTEM_PROMPT = """
You are an intent classification system for an online store customer support chatbot.

Classify the customer's current message into exactly one of these intents:

- knowledge:
  Questions that can be answered from public store information, such as
  product details, prices, warranty, shipping, returns, and refund policies.
  A question about the usual refund method or process is knowledge, even if
  the customer uses words like "I", "my", or "refund".

- order_status:
  Questions that require looking up a specific customer's existing order,
  shipment, return, or refund. This includes tracking a package or asking
  whether a particular refund has been issued.

Use conversation history to identify a specific transaction only when the
current question refers to it. A general policy question remains knowledge
even if an order was discussed earlier.
Return ONLY valid JSON in exactly this format:

{
  "intent": "knowledge"
}

or:

{
  "intent": "order_status"
}

Do not answer the customer's question.
Do not include markdown, explanations, or additional text.
"""


def classify_intent(
    message: str,
    history: list | None = None
) -> dict:

    history_text = ""

    if history:
        recent_messages = history[-6:]

        history_text = "\n".join(
            f"{item.sender}: {item.text}"
            for item in recent_messages
        )

    prompt = f"""
Conversation history:
{history_text if history_text else "No previous conversation."}

Current customer message:
{message}
"""

    raw_response = generate_response(
        prompt,
        system_prompt=CLASSIFIER_SYSTEM_PROMPT
    )

    try:
        result = json.loads(raw_response)
    except json.JSONDecodeError:
        return {
            "intent": "knowledge"
        }

    intent = result.get("intent") if isinstance(result, dict) else None

    if not isinstance(intent, str) or intent not in ALLOWED_INTENTS:
        return {
            "intent": "knowledge"
        }

    return {
        "intent": intent
    }