"""Compute retrieval and answer evaluation metrics."""

from collections.abc import Mapping, Sequence


def hit_at_k(
    ranked_chunks: Sequence[Mapping[str, int | str]],
    expected_pages: Sequence[int],
    k: int,
) -> bool:
    """Return whether any of the first k chunks is on an expected PDF page."""
    if k < 0:
        raise ValueError("k must be non-negative.")

    return any(chunk["page"] in expected_pages for chunk in ranked_chunks[:k])
