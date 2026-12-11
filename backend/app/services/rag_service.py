import re

from app.rag.retriever import retrieve
from app.services.llm_service import generate_response
from app.services.query_rewriter import rewrite_query


def generate_rag_response(question: str, history: list | None = None) -> dict:
    search_queries = rewrite_query(
        question,
        history
    )

    all_results = []

    for search_query in search_queries:
        query_results = retrieve(search_query, top_k=5)
        all_results.extend(query_results)

    all_results.sort(key=lambda result: result["distance"])

    results = []
    seen_texts = set()

    for result in all_results:
        if result["text"] not in seen_texts:
            results.append(result)
            seen_texts.add(result["text"])

    if not results:
        return {
            "response": "I couldn't find relevant information in the store knowledge base.",
            "sources": []
        }

    context_parts = []

    for result in results:
        context_parts.append(
            f"Source: {result['source']}\n"
            f"{result['text']}"
        )

    context = "\n\n".join(context_parts)

    history_text = ""

    if history:
        recent_messages = history[-6:]

        history_text = "\n".join(
            f"{item.sender}: {item.text}"
            for item in recent_messages
        )

    prompt = f"""
Answer the customer's question using only the store information below.

Use the conversation history only to understand what the customer is referring to.

Do not invent store information.
If the answer is not contained in the provided information,
say that you do not have enough information.

Cite each factual claim using [source: filename], copying the filename
exactly from the matching Source line in Store information.
If the answer uses information from two documents, cite both.
Cite only documents that support the answer.

Conversation history:
{history_text if history_text else "No previous conversation."}

Store information:
{context}

Customer question:
{question}
"""

    answer = generate_response(prompt)

    available_sources = {result["source"] for result in results}
    citation_pattern = r"[ \t]*\[source:\s*([^\]\r\n]+)\]"
    sources = []

    for match in re.finditer(citation_pattern, answer, re.IGNORECASE):
        source = match.group(1).strip()
        if source in available_sources and source not in sources:
            sources.append(source)

    return {
        "response": re.sub(citation_pattern, "", answer, flags=re.IGNORECASE).strip(),
        "sources": sources,
    }