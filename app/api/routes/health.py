from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas.health import HealthResponse, ReadinessResponse
from app.db.session import get_db_session

router = APIRouter(tags=["health"])


@router.get("/live", response_model=HealthResponse)
async def liveness() -> HealthResponse:
    return HealthResponse(status="alive")


@router.get("/ready", response_model=ReadinessResponse)
async def readiness(
    db: AsyncSession = Depends(get_db_session),
) -> ReadinessResponse:
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": "not_ready",
                "database": "disconnected",
            },
        ) from None
    return ReadinessResponse(status="ready", database="connected")
