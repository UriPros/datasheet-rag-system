"""Answer a question from the retrieved chunks, citing where each fact comes from.

One LLM call gets the instructions, the last MAX_HISTORY messages, the chunks and the question. 
If the chunks do not contain the answer, the model says so instead of inventing one (abstention).
Contract: answer(question, chunks, history, model, temperature) -> {"answer": "...", "sources": [cited chunks]}
"""

import json

from config import LLM_MODEL, MAX_HISTORY, TEMPERATURE
from rag.errors import LLMError
from rag.llm import ANSWER_FORMAT, SYSTEM_PROMPT, ask_llm


def _build_user_message(question, chunks):
    """Build the text of the "user" message: one line per chunk with its page, then the question."""

    lines = []
    for i, chunk in enumerate(chunks):

        number = i + 1
        doc_name = chunk["doc"]

        page_number = chunk["page"]
        text = chunk["text"]


        line = f"[{number}] {doc_name}, page {page_number}: {text}"
        lines.append(line)

    # The question goes last, so the model knows what to answer
    lines.append(f"Question: {question}")

    user_message = "\n".join(lines)

    return user_message



def answer(question, chunks, history, model=LLM_MODEL, temperature=TEMPERATURE):
    """Answer the question from the chunks and return {"answer": "...", "sources": [cited chunks]}.

    The model returns the numbers of the fragments it used, and only numbers of real fragments are kept.
    """

    # Chat history (earlier messages)
    earlier_messages = []
    for message in history[-MAX_HISTORY:]:
        earlier_messages.append({"role": message["role"], "content": message["content"]})

    user_message = _build_user_message(question, chunks)
    reply = ask_llm(SYSTEM_PROMPT, user_message, model, temperature, format=ANSWER_FORMAT, history=earlier_messages)

    try:
        result = json.loads(reply)
    except json.JSONDecodeError:
        raise LLMError("The model gave a reply that could not be read. Try again.")


    # Keep only numbers of real fragments, without repeats
    sources = []
    for source in result["sources"]:
        if 1 <= source <= len(chunks):

            chunk = chunks[source - 1]

            if chunk not in sources:
                sources.append(chunk)

    # No real fragment cited (not found, or invented): show the model's not-found sentence
    if len(sources) == 0:
        final_answer = {"answer": result["not_found"], "sources": []}
    else:
        final_answer = {"answer": result["answer"], "sources": sources}

    return final_answer