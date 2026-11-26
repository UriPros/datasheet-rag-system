"""Answer a question from the retrieved chunks, citing their pages.

One LLM call gets the instructions, the chunks and the question. If the chunks do not contain
the answer, the model says so instead of inventing one (abstention).
Contract: answer(question, chunks, history) -> {"answer": "...", "pages": [3, 7]}
"""
