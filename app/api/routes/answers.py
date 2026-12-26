from time import perf_counter

import structlog
from fastapi import APIRouter, Depends, HTTPException, status

from app.answering.models import AnswerRequest, AnswerResponse
from app.answering.provider import (
    OpenAICompatibleProvider,
    ProviderConfigurationError,
)
from app.answering.service import AnswerService
from app.observability.metrics import record_operation
from app.retrieval.runtime import retrieval_service
from app.security.auth import get_current_principal
from app.security.models import Principal

router = APIRouter(prefix="/v1", tags=["answers"])
answer_service = AnswerService(retrieval_service, OpenAICompatibleProvider())
logger = structlog.get_logger(__name__)


@router.post("/answer", response_model=AnswerResponse)
async def answer_question(
    request: AnswerRequest,
    principal: Principal = Depends(get_current_principal),
) -> AnswerResponse:
    started = perf_counter()
    try:
        result = await answer_service.answer(
            request.query,
            request.mode,
            request.top_k,
            principal,
        )
    except ProviderConfigurationError as exc:
        record_operation(
            "answer",
            request.mode,
            "provider_unconfigured",
            perf_counter() - started,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from None
    except Exception:
        record_operation(
            "answer", request.mode, "error", perf_counter() - started
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Answer generation is temporarily unavailable",
        ) from None

    duration = perf_counter() - started
    record_operation(
        "answer",
        request.mode,
        "abstained" if result.abstained else "ok",
        duration,
        result_count=len(result.citations),
    )
    logger.info(
        "answer_completed",
        mode=request.mode,
        citation_count=len(result.citations),
        abstained=result.abstained,
        latency_ms=round(duration * 1000, 3),
    )
    return result
