"""Split page texts into chunks that keep their page number.

Chunks never cross a page boundary, so every chunk has exactly one page: answers can cite it
and Hit@k stays fair. Size and overlap come from config.py and are chosen in experiment 2.
Contract: chunk_pages(pages) -> [{"page": 3, "text": "..."}, ...]
"""
