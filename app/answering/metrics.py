from collections.abc import Sequence
from uuid import UUID


def citation_precision(
    cited_chunk_ids: Sequence[UUID], retrieved_chunk_ids: set[UUID]
) -> float:
    if not cited_chunk_ids:
        return 0.0
    return sum(
        chunk_id in retrieved_chunk_ids for chunk_id in cited_chunk_ids
    ) / len(cited_chunk_ids)


def citation_recall(
    cited_chunk_ids: Sequence[UUID], relevant_chunk_ids: set[UUID]
) -> float:
    if not relevant_chunk_ids:
        return 0.0
    return len(set(cited_chunk_ids) & relevant_chunk_ids) / len(
        relevant_chunk_ids
    )
