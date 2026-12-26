from uuid import uuid4

from starlette.concurrency import run_in_threadpool

from app.answering.models import AnswerDraft, AnswerResponse, Citation
from app.answering.provider import AnswerProvider
from app.retrieval.models import RetrievalMode
from app.retrieval.service import RetrievalService
from app.security.models import Principal


class AnswerService:
    def __init__(
        self,
        retrieval: RetrievalService,
        provider: AnswerProvider,
    ) -> None:
        self.retrieval = retrieval
        self.provider = provider

    async def answer(
        self,
        query: str,
        mode: RetrievalMode,
        top_k: int,
        principal: Principal | None = None,
    ) -> AnswerResponse:
        evidence = await run_in_threadpool(
            self.retrieval.search, query, mode, top_k, principal
        )
        trace_id = uuid4()
        if not evidence:
            return AnswerResponse(
                answer=(
                    "I do not have enough evidence to answer that question."
                ),
                citations=[],
                abstained=True,
                trace_id=trace_id,
                retrieval_mode=mode,
            )

        draft = await self.provider.generate(query, evidence)
        return self._validate_draft(draft, evidence, trace_id, mode)

    @staticmethod
    def _validate_draft(
        draft: AnswerDraft,
        evidence,
        trace_id,
        mode: RetrievalMode,
    ) -> AnswerResponse:
        by_id = {hit.chunk_id: hit for hit in evidence}
        unique_ids = list(dict.fromkeys(draft.citations))
        citations_are_valid = bool(unique_ids) and all(
            citation_id in by_id for citation_id in unique_ids
        )
        if draft.abstained:
            return AnswerResponse(
                answer=draft.answer
                or "I do not have enough evidence to answer that question.",
                citations=[],
                abstained=True,
                trace_id=trace_id,
                retrieval_mode=mode,
            )
        if not citations_are_valid or not draft.answer.strip():
            return AnswerResponse(
                answer=(
                    "I could not produce an answer supported by the "
                    "retrieved evidence."
                ),
                citations=[],
                abstained=True,
                trace_id=trace_id,
                retrieval_mode=mode,
            )

        citations = [
            Citation(
                chunk_id=hit.chunk_id,
                document_id=hit.document_id,
                title=hit.title,
                page_start=hit.page_start,
                page_end=hit.page_end,
                section=hit.section,
            )
            for hit in (by_id[citation_id] for citation_id in unique_ids)
        ]
        return AnswerResponse(
            answer=draft.answer,
            citations=citations,
            abstained=False,
            trace_id=trace_id,
            retrieval_mode=mode,
        )
