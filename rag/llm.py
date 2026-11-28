"""Everything about the LLM, in one place: the prompts, the answer format and the call itself.

In the interview we may be asked to edit a prompt on the spot: like config.py for numbers,
this file is the single place to change them. ask_llm() is the only function that talks to Ollama.
"""

import ollama

from rag.errors import LLMError


# Rules sent as the "system" message with every question.
# The last sentence is our own touch: football-style answers that keep the facts intact.
SYSTEM_PROMPT = (
    "You answer questions about one or more technical documents using ONLY the fragments given. "

    "Each fragment is one line that starts with its number, its document and its page, "
    "like '[2] 74LS157.pdf, page 3:'. "
    
    "In 'sources', list only the numbers of the fragments you actually used. "
    
    "When the fragments come from several documents, say which document each fact comes from. "
    
    "If the question asks to compare, answer with a Markdown table, one column per document. "
    
    "If the fragments do not contain the answer, set 'answer' to '' and 'sources' to [], without guessing. "
    
    "Earlier messages of the conversation may come before the fragments: use them only to "
    "understand follow-up questions like 'And for Timer1?'. The facts must come from the fragments. "
    
    "Always fill 'not_found' with one short sentence saying that the documents do not say it. "
    
    "Answer in the same language as the question. "
    
    "Write as an excited football radio commentator, using football metaphors "
    "(goals, offside, red cards, VAR, extra time...), but keep every number and fact exactly "
    "as in the fragments."
)


# Map step: one short summary per block of pages.
SUMMARY_PROMPT = (
    "You summarise one part of a technical document. "
    "In two sentences, say what topics this part covers. "
    "Do not add anything that is not in the text."
)


# Reduce step: the welcome message, from the whole document or from the block summaries.
WELCOME_PROMPT = (
    "You write the welcome message of a chatbot that answers questions about a technical document. "
    "From the text given, write 2 or 3 sentences: start with 'Welcome to LSDatasheet!', "
    "say what the whole document is about, and offer to help. "
    "Write as an excited football radio commentator, using football metaphors "
    "(goals, offside, red cards, VAR, extra time...) but do not invent any fact."
)

# Shape the model must follow in its reply (passed to Ollama as format=).
# Example: {"answer": "4.75 V to 5.25 V", "sources": [1, 3], "not_found": "Offside! Not in the documents!"}
ANSWER_FORMAT = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "sources": {"type": "array", "items": {"type": "integer"}},
        "not_found": {"type": "string"},
    },
    "required": ["answer", "sources", "not_found"],
}


# Safety limit for one reply: a small model can get stuck inside the JSON and never stop
MAX_REPLY_TOKENS = 1024


def ask_llm(prompt, text, model, temperature, format=None, history=None):
    """Send the initial prompt and a text to the local LLM and return its reply as plain text."""
 
    messages = [
        {"role": "system", "content": prompt},
    ]

    # Earlier turns of the conversation, between the rules and the new question
    if history is not None:
        messages.extend(history)

    messages.append({"role": "user", "content": text})

    # ConnectionError: Ollama is not running. ResponseError: the model is not downloaded.
    try:
        response = ollama.chat(
            model=model,
            messages=messages,
            options={"temperature": temperature, "num_predict": MAX_REPLY_TOKENS},
            think=False,
            format=format
        )
    except (ConnectionError, ollama.ResponseError):
        raise LLMError(f"Cannot reach the model {model}. Is Ollama running?")

    reply = response.message.content

    return reply