"""Validate an uploaded PDF and extract its text page by page.

Raises a custom exception when the file is not a PDF or has no extractable text (scanned),
so the interface can show a clear message. Splitting into chunks lives in chunker.py.
Contract: load_pdf(path) -> [{"page": 1, "text": "..."}, ...], pages numbered from 1.
"""
