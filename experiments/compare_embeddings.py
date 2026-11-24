"""Compare embedding models with a fixed chunking configuration."""

import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from experiments.metrics import hit_at_k


def load_answerable_questions() -> list[dict]:
    """Load the benchmark questions with reference answers for retrieval scoring."""
    questions_path = Path(__file__).with_name("data") / "questions.json"
    questions = json.loads(questions_path.read_text(encoding="utf-8"))
    return [question for question in questions if question["answerable"] is True]


def score_retrieval(
    questions: Sequence[dict],
    retrieve: Callable[[str, int], Sequence[Mapping[str, int | str]]],
) -> dict[str, float]:
    """Return Hit@3 and Hit@5 as fractions for answerable benchmark questions."""
    if not questions:
        raise ValueError("At least one answerable question is required.")

    hits_at_3 = 0
    hits_at_5 = 0
    for question in questions:
        # Both cutoffs use the same ranking from a single retrieval call.
        chunks = retrieve(question["question"], 5)
        expected_pages = question["expected_pages"]
        hits_at_3 += hit_at_k(chunks, expected_pages, 3)
        hits_at_5 += hit_at_k(chunks, expected_pages, 5)

    return {
        "hit_at_3": hits_at_3 / len(questions),
        "hit_at_5": hits_at_5 / len(questions),
    }
