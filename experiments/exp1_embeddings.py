"""Experiment 1: compare three embedding models with the chunking fixed.

Each model has its own speciality:
- all-MiniLM-L6-v2: small and fast.
- BAAI/bge-small-en-v1.5: the same size, but trained specifically for retrieval.
- BAAI/bge-m3: multilingual and bigger, for questions in Catalan or Spanish.
Only the model changes: chunking stays at CHUNK_SIZE and CHUNK_OVERLAP from config.py.
Reports Hit@3, Hit@5, the time to prepare a PDF and the mean time per question,
plus Hit@5 per language and the questions each model misses (for the error analysis).
Run from the project root: python -m experiments.exp1_embeddings
"""

import io
from contextlib import redirect_stdout

from config import CHUNK_OVERLAP, CHUNK_SIZE
from experiments.common import load_answerable_questions, print_retrieval_tables, run_retrieval, save_tables

MODELS = [
    "all-MiniLM-L6-v2",
    "BAAI/bge-small-en-v1.5",
    "BAAI/bge-m3",
]

CHAT_ID = "exp1"


def exp1():
    """Run the retrieval with every model and print the tables."""

    questions = load_answerable_questions()

    runs = {}
    for model_name in MODELS:
        
        print(f"Running {model_name}...")
        runs[model_name] = run_retrieval(questions, CHAT_ID, model_name, CHUNK_SIZE, CHUNK_OVERLAP)

    print(f"\n{len(questions)} answerable questions, chunks of {CHUNK_SIZE} words, overlap {CHUNK_OVERLAP}\n")

    # Everything printed inside the "with" goes to "output" instead of the screen
    output = io.StringIO()
    with redirect_stdout(output):
        print_retrieval_tables(runs)

    print(output.getvalue())
    save_tables("exp1", output.getvalue())


if __name__ == "__main__":
    exp1()
