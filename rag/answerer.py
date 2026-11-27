"""Answer a question from the retrieved chunks, citing their pages.

One LLM call gets the instructions, the chunks and the question. If the chunks do not contain
the answer, the model says so instead of inventing one (abstention).
Contract: answer(question, chunks, history) -> {"answer": "...", "pages": [3, 7]}
"""

import json

from rag.llm import ANSWER_FORMAT, SYSTEM_PROMPT, ask_llm


def _build_user_message(question, chunks):
    """Build the text of the "user" message: one line per chunk with its page, then the question."""

    lines = []
    for chunk in chunks:

        page_number = chunk["page"]
        text = chunk["text"]

        line = f"Page {page_number}: {text}"
        lines.append(line)

    # The question in last position, so the model knows what to answer
    lines.append(f"Question: {question}")

    user_message = "\n".join(lines)

    return user_message



def answer(question, chunks, history):
    """Answer the question from the chunks and return {"answer": "...", "pages": [3, 7]}.

    The prompt asks the model to cite only the pages it used; the code checks it.
    """

    # history is not used yet (conversation memory is optional)

    user_message = _build_user_message(question, chunks)
    reply = ask_llm(SYSTEM_PROMPT, user_message, format=ANSWER_FORMAT)

    result = json.loads(reply)

    given_pages = []
    for chunk in chunks:
        given_pages.append(chunk["page"])

    valid_pages = []
    for page in result["pages"]:
        if page in given_pages and page not in valid_pages:
            valid_pages.append(page)


    # No real page cited (not found, or invented): show the model's not-found sentence
    if len(valid_pages) == 0:
        final_answer = {"answer": result["not_found"], "pages": []}
    else:
        final_answer = {"answer": result["answer"], "pages": valid_pages}

    return final_answer