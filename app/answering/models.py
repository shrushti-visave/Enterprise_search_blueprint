from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.retrieval.models import RetrievalMode


class AnswerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=2000)
    mode: RetrievalMode = "hybrid"
    top_k: int = Field(default=8, ge=1, le=20)


class Citation(BaseModel):
    chunk_id: UUID
    document_id: UUID
    title: str
    page_start: int | None
    page_end: int | None
    section: str | None


class AnswerDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str = Field(max_length=10000)
    citations: list[UUID] = Field(default_factory=list, max_length=20)
    abstained: bool = False


class AnswerResponse(BaseModel):
    answer: str
    citations: list[Citation]
    abstained: bool
    trace_id: UUID
    retrieval_mode: RetrievalMode
