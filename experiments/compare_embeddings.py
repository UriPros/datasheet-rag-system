"""Compare embedding models with a fixed chunking configuration."""

import argparse
import json
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import config
from experiments.metrics import hit_at_k


def load_questions() -> list[dict]:
    """Load the benchmark questions and their reference labels."""
    questions_path = Path(__file__).with_name("data") / "questions.json"
    return json.loads(questions_path.read_text(encoding="utf-8"))


def load_answerable_questions() -> list[dict]:
    """Load only the questions that have a correct page for retrieval scoring."""
    return [question for question in load_questions() if question["answerable"] is True]


def score_retrieval(
    questions: Sequence[dict],
    retrieve: Callable[[str, int], Sequence[Mapping[str, int | str]]],
) -> dict[str, float]:
    """Return hit rates and mean retrieval time in seconds for answerable questions."""
    if not questions:
        raise ValueError("At least one answerable question is required.")

    hits_at_3 = 0
    hits_at_5 = 0
    total_retrieval_seconds = 0.0
    for question in questions:
        # Both cutoffs use the same ranking from a single retrieval call.
        start = perf_counter()
        chunks = retrieve(question["question"], 5)
        total_retrieval_seconds += perf_counter() - start
        expected_pages = question["expected_pages"]
        hits_at_3 += hit_at_k(chunks, expected_pages, 3)
        hits_at_5 += hit_at_k(chunks, expected_pages, 5)

    return {
        "hit_at_3": hits_at_3 / len(questions),
        "hit_at_5": hits_at_5 / len(questions),
        "mean_retrieval_seconds": total_retrieval_seconds / len(questions),
    }


def run_retrieval_trial() -> dict:
    """Index and score one document at a time using the active configuration."""
    from rag import ingest, retrieve

    if not all(
        hasattr(module, function)
        for module, function in [
            (ingest, "load_pdf"),
            (ingest, "chunk_pages"),
            (retrieve, "index_chunks"),
            (retrieve, "retrieve"),
        ]
    ):
        raise RuntimeError("This experiment needs the PDF ingestion and retrieval backend.")

    questions_by_document = defaultdict(list)
    for question in load_answerable_questions():
        questions_by_document[question["document"]].append(question)
    if not questions_by_document:
        raise ValueError("At least one answerable question is required.")

    documents = {}
    for document, questions in questions_by_document.items():
        start = perf_counter()
        pages = ingest.load_pdf(Path(config.EXAMPLES_DIR) / document)
        chunks = ingest.chunk_pages(pages)
        retrieve.index_chunks(chunks)
        prepare_seconds = perf_counter() - start
        documents[document] = {
            "questions": len(questions),
            "prepare_seconds": prepare_seconds,
            **score_retrieval(questions, retrieve.retrieve),
        }

    count = sum(item["questions"] for item in documents.values())
    return {
        "embedding_model": config.EMBEDDING_MODEL,
        "chunk_size": config.CHUNK_SIZE,
        "chunk_overlap": config.CHUNK_OVERLAP,
        "questions": count,
        **{
            metric: sum(item[metric] * item["questions"] for item in documents.values()) / count
            for metric in ("hit_at_3", "hit_at_5", "mean_retrieval_seconds")
        },
        "documents": documents,
    }


def main() -> None:
    """Run one configuration in a fresh process with a temporary vector database."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=config.EMBEDDING_MODEL)
    parser.add_argument("--chunk-size", type=int, default=config.CHUNK_SIZE)
    parser.add_argument("--chunk-overlap", type=int, default=config.CHUNK_OVERLAP)
    args = parser.parse_args()
    if not args.model:
        parser.error("--model is required until EMBEDDING_MODEL is set in config.py")
    if args.chunk_size is None or args.chunk_size <= 0:
        parser.error("--chunk-size must be a positive integer")
    if args.chunk_overlap is None or not 0 <= args.chunk_overlap < args.chunk_size:
        parser.error("--chunk-overlap must be between zero and chunk size minus one")

    # Set these before the backend imports so each trial starts with a single model.
    config.EMBEDDING_MODEL = args.model
    config.CHUNK_SIZE = args.chunk_size
    config.CHUNK_OVERLAP = args.chunk_overlap
    try:
        with TemporaryDirectory(prefix="lsdatasheet-benchmark-") as database:
            config.CHROMA_DIR = database
            results = run_retrieval_trial()
    except RuntimeError as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
