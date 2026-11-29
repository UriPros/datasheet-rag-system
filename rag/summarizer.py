"""Write the welcome message that summarises the whole document.

Strategy: if the PDF has a table of contents, its titles already describe the whole document,
so the welcome message is written from them in one call. Otherwise (map-reduce), the words of
the document are cut into blocks of SUMMARY_BLOCK_WORDS words, each block is summarised on its
own (map), and the welcome message is written from those summaries (reduce).
Contract: summarize(pages, toc=None) -> the welcome message.
"""

from config import SUMMARY_BLOCK_WORDS, LLM_MODEL, TEMPERATURE
from rag.llm import ask_llm, WELCOME_PROMPT, SUMMARY_PROMPT


def summarize(pages, toc=None):
    """Return the welcome message, covering the whole document."""

    # The PDF has a table of contents
    if toc is not None:
        
        toc_text = "Table of contents:\n" + "\n".join(toc)
        welcome = ask_llm(WELCOME_PROMPT, toc_text, LLM_MODEL, TEMPERATURE)
        
        return welcome

    # The PDF has no table of contents. We need to do map-reduce
    all_words = []
    for page in pages:
        page_words = page["text"].split()
        all_words.extend(page_words)

    # Cut them into blocks of SUMMARY_BLOCK_WORDS words (pages do not matter for the summary)
    blocks = []
    for start in range(0, len(all_words), SUMMARY_BLOCK_WORDS):

        end = start + SUMMARY_BLOCK_WORDS
        block_text = " ".join(all_words[start:end])
        blocks.append(block_text)

    # Summarise each block
    summaries = []
    for block in blocks:
        summary = ask_llm(SUMMARY_PROMPT, block, LLM_MODEL, TEMPERATURE)
        summaries.append(summary)

    all_summaries = "\n".join(summaries)
    welcome = ask_llm(WELCOME_PROMPT, all_summaries, LLM_MODEL, TEMPERATURE)

    return welcome