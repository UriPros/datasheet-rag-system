"""Split page texts into chunks that keep their page number.

Chunks never cross a page boundary, so every chunk has exactly one page: answers can cite it
and Hit@k stays fair. Size and overlap are counted in words and come from config.py; they are
chosen in experiment 2, which can pass other values without editing config.py.
Contract: chunk_pages(pages) -> [{"page": 3, "text": "..."}, ...]
"""

import sys

from config import CHUNK_OVERLAP, CHUNK_SIZE


def chunk_pages(pages, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Split every page into chunks of `size` words that share `overlap` words with the next one."""
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")

    # How far each chunk starts after the previous one.
    step = size - overlap

    chunks = []
    for page in pages:

        words = page["text"].split()

        # start = 0, step, 2*step... (like for (start = 0; start < len; start += step) in C)
        for start in range(0, len(words), step):

            end = start + size

            chunk_text = " ".join(words[start:end])

            chunks.append({"page": page["page"], "text": chunk_text})

            # This chunk already reaches the end of the page: a next one would only repeat words.
            if end >= len(words):
                break

    return chunks


if __name__ == "__main__":
    # Test this module alone: python -m rag.chunker docs/examples/74LS157.pdf
    from rag.ingest import load_pdf

    chunks = chunk_pages(load_pdf(sys.argv[1]))
    print(f"{len(chunks)} chunks")
    print(chunks[0])
