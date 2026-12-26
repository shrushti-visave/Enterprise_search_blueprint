from time import perf_counter

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from starlette.concurrency import run_in_threadpool

from app.api.schemas.search import SearchRequest, SearchResponse
from app.observability.metrics import record_operation
from app.retrieval.runtime import retrieval_service
from app.security.auth import get_current_principal
from app.security.models import Principal

router = APIRouter(prefix="/v1", tags=["search"])
logger = structlog.get_logger(__name__)


@router.post("/search", response_model=SearchResponse)
async def search(
    request: SearchRequest,
    principal: Principal = Depends(get_current_principal),
) -> SearchResponse:
    started = perf_counter()
    try:
        results = await run_in_threadpool(
            retrieval_service.search,
            request.query,
            request.mode,
            request.top_k,
            principal,
        )
    except Exception:
        record_operation(
            "search", request.mode, "error", perf_counter() - started
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Retrieval backend is unavailable",
        ) from None

    duration = perf_counter() - started
    record_operation(
        "search", request.mode, "ok", duration, result_count=len(results)
    )
    logger.info(
        "search_completed",
        mode=request.mode,
        result_count=len(results),
        latency_ms=round(duration * 1000, 3),
    )

    return SearchResponse(
        query=request.query,
        mode=request.mode,
        results=results,
    )
