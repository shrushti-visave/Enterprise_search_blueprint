from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

RetrievalMode = Literal["bm25", "dense", "hybrid"]


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=2000)
    mode: RetrievalMode = "bm25"
    top_k: int = Field(default=10, ge=1, le=50)

    @field_validator("query")
    @classmethod
    def strip_query(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("query must contain non-whitespace characters")
        return normalized


class SearchHit(BaseModel):
    chunk_id: UUID
    document_id: UUID
    title: str
    department: str
    classification: str
    text: str
    page_start: int | None
    page_end: int | None
    section: str | None
    score: float
    rrf_score: float | None = None
    rerank_score: float | None = None


class SearchResponse(BaseModel):
    query: str
    mode: RetrievalMode
    results: list[SearchHit]


class RelevanceMetrics(BaseModel):
    recall_at_k: float
    mrr: float
    precision_at_k: float
    ndcg_at_k: float
    hit_rate_at_k: float
    context_precision: float
    context_recall: float
