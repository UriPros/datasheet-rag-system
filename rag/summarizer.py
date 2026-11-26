"""Write the welcome message that summarises the whole document.

A long document does not fit in the LLM context, so the summary uses the table of contents
when the PDF has one, and otherwise a map-reduce summary (one summary per large section, then
a summary of those summaries). A short document ends up as a single call.
Contract: summarize(pages) -> the welcome message.
"""
