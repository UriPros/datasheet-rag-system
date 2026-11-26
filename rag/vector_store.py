"""Embed chunks, store them in the local vector database and search it.

The same embedding model encodes chunks and questions, so their vectors are comparable.
Each record keeps the vector, the chunk text and its page.
Contract: index_chunks(chunks) -> None; retrieve(question, k) -> k chunks with page and text.
"""
