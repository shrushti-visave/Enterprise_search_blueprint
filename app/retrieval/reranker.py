from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

from app.core.config import get_settings
from app.retrieval.models import SearchHit

if TYPE_CHECKING:
    from sentence_transformers import CrossEncoder


class CrossEncoderReranker:
    def __init__(self, model: CrossEncoder | None = None) -> None:
        if model is None:
            from sentence_transformers import CrossEncoder

            settings = get_settings()
            cache_dir = Path(settings.embedding_cache_dir)
            cache_dir.mkdir(parents=True, exist_ok=True)
            model = CrossEncoder(
                settings.reranker_model,
                revision=settings.reranker_model_revision,
                cache_folder=str(cache_dir),
                max_length=512,
            )
        self._model = model

    def rerank(
        self, query: str, candidates: Sequence[SearchHit]
    ) -> list[SearchHit]:
        if not candidates:
            return []

        pairs = [(query, hit.text) for hit in candidates]
        scores = np.asarray(
            self._model.predict(pairs, show_progress_bar=False),
            dtype=np.float64,
        ).reshape(-1)
        if len(scores) != len(candidates):
            raise RuntimeError(
                "Reranker returned an unexpected number of scores"
            )

        ranked = sorted(
            zip(candidates, scores, strict=True),
            key=lambda item: (-float(item[1]), str(item[0].chunk_id)),
        )
        return [
            hit.model_copy(
                update={
                    "score": float(score),
                    "rerank_score": float(score),
                }
            )
            for hit, score in ranked
        ]
