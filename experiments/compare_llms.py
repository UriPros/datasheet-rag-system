"""Compare local LLMs using the selected retrieval configuration."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from time import perf_counter

import config
from experiments.compare_embeddings import load_questions


def collect_answers() -> dict:
    """Run one LLM on the full benchmark and record answers for manual grading."""
    from rag import generate, ingest, retrieve

    if not (
        hasattr(ingest, "load_pdf")
        and hasattr(ingest, "chunk_pages")
        and hasattr(retrieve, "index_chunks")
        and hasattr(retrieve, "retrieve")
        and hasattr(generate, "answer")
    ):
        raise RuntimeError("This experiment needs the ingestion, retrieval and generation backend.")

    questions_by_document = defaultdict(list)
    for question in load_questions():
        questions_by_document[question["document"]].append(question)

    preparation = {}
    answers = []
    for document, questions in questions_by_document.items():
        start = perf_counter()
        pages = ingest.load_pdf(Path(config.EXAMPLES_DIR) / document)
        retrieve.index_chunks(ingest.chunk_pages(pages))
        preparation[document] = perf_counter() - start

        for question in questions:
            start = perf_counter()
            chunks = retrieve.retrieve(question["question"], config.TOP_K)
            # Each question is judged independently, so previous answers cannot help it.
            result = generate.answer(question["question"], chunks, [])
            elapsed = perf_counter() - start
            answers.append({
                **question,
                "answer": result["answer"],
                "cited_pages": result["pages"],
                "retrieved_pages": [chunk["page"] for chunk in chunks],
                "answer_seconds": elapsed,
                "grade": None,
                "abstained": None,
            })

    return {
        "llm": config.LLM_MODEL,
        "embedding_model": config.EMBEDDING_MODEL,
        "chunk_size": config.CHUNK_SIZE,
        "chunk_overlap": config.CHUNK_OVERLAP,
        "top_k": config.TOP_K,
        "temperature": config.TEMPERATURE,
        "prepare_seconds": preparation,
        "answers": answers,
    }


def grade_answers(answers: list[dict]) -> dict:
    """Calculate accuracy, abstention and latency from manually reviewed answers."""
    answerable = [answer for answer in answers if answer["answerable"]]
    unanswerable = [answer for answer in answers if not answer["answerable"]]
    if not answerable or not unanswerable:
        raise ValueError("The benchmark needs both answerable and unanswerable questions.")

    for answer in answers:
        if type(answer["abstained"]) is not bool:
            raise ValueError(f"{answer['id']}: set 'abstained' to true or false.")
    for answer in answerable:
        grade = answer["grade"]
        if isinstance(grade, bool) or grade not in (0, 0.5, 1):
            raise ValueError(f"{answer['id']}: set 'grade' to 0, 0.5 or 1.")

    return {
        "accuracy": mean(answer["grade"] for answer in answerable),
        "abstention_rate": mean(answer["abstained"] for answer in unanswerable),
        "false_refusals": sum(answer["abstained"] for answer in answerable),
        "mean_answer_seconds": mean(answer["answer_seconds"] for answer in answers),
    }


def main() -> None:
    """Collect one model's answers or score a manually graded result file."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Collect answers and timing for one local model.")
    run.add_argument("--model", required=True, help="Ollama model tag.")
    run.add_argument("--output", required=True, type=Path)
    score = commands.add_parser("score", help="Read a manually graded result file.")
    score.add_argument("file", type=Path)
    args = parser.parse_args()

    try:
        if args.command == "score":
            trial = json.loads(args.file.read_text(encoding="utf-8"))
            print(json.dumps(grade_answers(trial["answers"]), indent=2))
            return

        if not config.EMBEDDING_MODEL or config.CHUNK_SIZE is None or config.CHUNK_OVERLAP is None:
            parser.error("Set the winning retrieval configuration in config.py after experiments 1 and 2.")
        # Keep any existing result file safe and give each run its own index.
        if args.output.exists():
            parser.error(f"Output already exists: {args.output}")
        config.LLM_MODEL = args.model
        with TemporaryDirectory(prefix="lsdatasheet-llm-") as database:
            config.CHROMA_DIR = database
            trial = collect_answers()
        with args.output.open("x", encoding="utf-8") as output:
            json.dump(trial, output, indent=2, ensure_ascii=False)
            output.write("\n")
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
