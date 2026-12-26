from time import perf_counter

import structlog
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from pypdf.errors import PdfReadError
from starlette.concurrency import run_in_threadpool

from app.api.schemas.ingestion import IngestionResponse
from app.ingestion.models import DocumentMetadata
from app.ingestion.service import IngestionService
from app.observability.metrics import record_operation
from app.retrieval.runtime import retrieval_service
from app.security.auth import get_current_principal
from app.security.models import Principal

router = APIRouter(prefix="/v1/documents", tags=["documents"])
service = IngestionService()
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
logger = structlog.get_logger(__name__)


@router.post("/ingest", response_model=IngestionResponse)
async def ingest_document(
    file: UploadFile = File(...),
    title: str = Form(..., min_length=1, max_length=1024),
    department: str = Form(..., min_length=1, max_length=255),
    classification: str = Form(..., min_length=1, max_length=255),
    source_uri: str | None = Form(default=None, max_length=2048),
    principal: Principal = Depends(get_current_principal),
) -> IngestionResponse:
    started = perf_counter()
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        record_operation(
            "ingest", "upload", "too_large", perf_counter() - started
        )
        raise HTTPException(
            status_code=413,
            detail="Uploaded file exceeds the 50 MB limit",
        )

    if not content:
        record_operation("ingest", "upload", "empty", perf_counter() - started)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Uploaded file is empty",
        )

    try:
        metadata = DocumentMetadata(
            title=title,
            department=department,
            classification=classification,
            source_uri=source_uri,
        )
        if not principal.can_read_classification(metadata.classification):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient clearance for this classification",
            )
        result = await run_in_threadpool(
            service.ingest,
            content,
            file.filename or "uploaded",
            metadata,
            tenant_id=principal.tenant_id,
            owner_id=principal.subject,
            access_roles=set(principal.roles),
            access_department=principal.department,
        )
        await run_in_threadpool(retrieval_service.index_document, result)
    except HTTPException:
        raise
    except (ValueError, PdfReadError) as exc:
        record_operation(
            "ingest", "parse", "invalid", perf_counter() - started
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    duration = perf_counter() - started
    record_operation(
        "ingest",
        result.source_type.value,
        "duplicate" if result.duplicated else "ok",
        duration,
        result_count=result.chunk_count,
    )
    logger.info(
        "document_ingested",
        source_type=result.source_type.value,
        chunk_count=result.chunk_count,
        duplicated=result.duplicated,
        latency_ms=round(duration * 1000, 3),
    )
    return IngestionResponse(
        document_id=result.document_id,
        checksum=result.checksum,
        source_type=result.source_type,
        metadata=result.metadata,
        chunk_count=result.chunk_count,
        chunks=result.chunks,
        duplicated=result.duplicated,
    )
