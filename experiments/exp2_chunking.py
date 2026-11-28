"""Experiment 2: compare chunking configurations with the winning embedding model fixed.

The model is EMBEDDING_MODEL from config.py: set it to the winner of experiment 1 first.
Three chunk sizes around the current one, counted in words:
- 100 words: small chunks, precise, but each one has little context.
- 200 words: the configuration the app used until now.
- 400 words: more context, but the answer is mixed with other text, and a model that
  reads few tokens (all-MiniLM-L6-v2 reads 256) ignores the end of the chunk.
The overlap is always 20% of the size, so the comparison is about the size.
Reports Hit@3 and Hit@5, with the same latency, language and error tables as experiment 1.
Run from the project root: python -m experiments.exp2_chunking
"""

import io
from contextlib import redirect_stdout

from config import EMBEDDING_MODEL
from experiments.common import load_answerable_questions, print_retrieval_tables, run_retrieval, save_tables

CHUNKINGS = [
    (100, 20),   # (size, overlap)
    (200, 40),
    (400, 80),
]

CHAT_ID = "exp2"


def exp2():
    """Run the retrieval with every chunking configuration and print the tables."""
    questions = load_answerable_questions()

    runs = {}
    for size, overlap in CHUNKINGS:
        
        name = f"{size} words, overlap {overlap}"
        print(f"Running {name}...")
        runs[name] = run_retrieval(questions, CHAT_ID, EMBEDDING_MODEL, size, overlap)

    print(f"\n{len(questions)} answerable questions, embedding model {EMBEDDING_MODEL}\n")
    
    # Everything printed inside the "with" goes to "output" instead of the screen
    output = io.StringIO()
    with redirect_stdout(output):
        print_retrieval_tables(runs)

    print(output.getvalue())
    save_tables("exp2", output.getvalue())


if __name__ == "__main__":
    exp2()
