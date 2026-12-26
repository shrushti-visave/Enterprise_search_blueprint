from uuid import uuid4

from app.answering.metrics import citation_precision, citation_recall


def test_citation_precision_rejects_ids_outside_retrieved_context() -> None:
    valid, invalid = uuid4(), uuid4()

    assert citation_precision([valid, invalid], {valid}) == 0.5


def test_citation_recall_uses_labeled_relevant_chunks() -> None:
    relevant, other = uuid4(), uuid4()

    assert citation_recall([relevant], {relevant, other}) == 0.5
    assert citation_recall([], set()) == 0.0
