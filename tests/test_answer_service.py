from uuid import uuid4

import pytest

from app.answering.models import AnswerDraft
from app.answering.service import AnswerService
from app.retrieval.models import SearchHit


class FakeRetrieval:
    def __init__(self, hits: list[SearchHit]) -> None:
        self.hits = hits

    def search(self, query, mode, top_k, principal=None):
        return self.hits[:top_k]


class FakeProvider:
    def __init__(self, draft: AnswerDraft) -> None:
        self.draft = draft
        self.calls = 0

    async def generate(self, query, evidence):
        self.calls += 1
        return self.draft


def make_hit() -> SearchHit:
    return SearchHit(
        chunk_id=uuid4(),
        document_id=uuid4(),
        title="Retention Schedule",
        department="Legal",
        classification="Internal",
        text="Business records are retained for seven years.",
        page_start=2,
        page_end=2,
        section="Retention",
        score=1.0,
    )


@pytest.mark.asyncio
async def test_answer_service_validates_and_maps_citations() -> None:
    hit = make_hit()
    provider = FakeProvider(
        AnswerDraft(answer="Seven years.", citations=[hit.chunk_id])
    )
    service = AnswerService(FakeRetrieval([hit]), provider)

    response = await service.answer("How long?", "bm25", 5)

    assert response.abstained is False
    assert response.answer == "Seven years."
    assert response.citations[0].chunk_id == hit.chunk_id
    assert response.citations[0].page_start == 2


@pytest.mark.asyncio
async def test_answer_service_abstains_on_invented_citation() -> None:
    hit = make_hit()
    provider = FakeProvider(
        AnswerDraft(answer="Unsupported.", citations=[uuid4()])
    )
    response = await AnswerService(FakeRetrieval([hit]), provider).answer(
        "Question", "bm25", 5
    )

    assert response.abstained is True
    assert response.citations == []


@pytest.mark.asyncio
async def test_answer_service_abstains_without_evidence() -> None:
    provider = FakeProvider(AnswerDraft(answer="", abstained=True))
    response = await AnswerService(FakeRetrieval([]), provider).answer(
        "Unknown", "bm25", 5
    )

    assert response.abstained is True
    assert response.citations == []
    assert provider.calls == 0
