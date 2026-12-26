from rank_bm25 import BM25Okapi

from app.ingestion.models import IngestionResult
from app.retrieval.models import SearchHit
from app.retrieval.tokenization import tokenize
from app.security.acl import can_read_document
from app.security.models import Principal


class BM25Retriever:
    def __init__(self) -> None:
        self._documents: dict[str, tuple[IngestionResult, object]] = {}
        self._index: BM25Okapi | None = None
        self._ordered: list[tuple[IngestionResult, object]] = []
        self._corpus: list[list[str]] = []

    def index_document(self, document: IngestionResult) -> None:
        self._documents[str(document.document_id)] = document
        self._ordered = [
            (stored_document, chunk)
            for stored_document in self._documents.values()
            for chunk in stored_document.chunks
        ]
        self._corpus = [tokenize(chunk.text) for _, chunk in self._ordered]
        self._index = BM25Okapi(self._corpus) if self._corpus else None

    def search(
        self,
        query: str,
        top_k: int,
        principal: Principal | None = None,
    ) -> list[SearchHit]:
        query_tokens = tokenize(query)
        if not query_tokens or not self._ordered:
            return []

        if principal is None:
            ordered = self._ordered
            corpus = self._corpus
            index = self._index
        else:
            filtered = [
                pair
                for pair in self._ordered
                if can_read_document(principal, pair[0])
            ]
            ordered = filtered
            corpus = [tokenize(chunk.text) for _, chunk in ordered]
            index = BM25Okapi(corpus) if corpus else None
        if index is None:
            return []

        scores = index.get_scores(query_tokens)
        ranked = sorted(
            enumerate(scores),
            key=lambda item: (
                -float(item[1]),
                str(ordered[item[0]][1].id),
            ),
        )
        results: list[SearchHit] = []

        query_token_set = set(query_tokens)
        for index, score in ranked:
            if not query_token_set.intersection(corpus[index]):
                continue
            document, chunk = ordered[index]
            results.append(
                SearchHit(
                    chunk_id=chunk.id,
                    document_id=document.document_id,
                    title=document.metadata.title,
                    department=document.metadata.department,
                    classification=document.metadata.classification,
                    text=chunk.text,
                    page_start=chunk.page_start,
                    page_end=chunk.page_end,
                    section=chunk.section,
                    score=float(score),
                )
            )
            if len(results) >= top_k:
                break

        return results
