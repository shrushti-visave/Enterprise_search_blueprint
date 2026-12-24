from fastapi import APIRouter, File, HTTPException, UploadFile, status
from pypdf.errors import PdfReadError

from app.api.schemas.ingestion import IngestionResponse
from app.ingestion.service import IngestionService

router = APIRouter(prefix="/v1/documents", tags=["documents"])
service = IngestionService()
MAX_UPLOAD_BYTES = 50 * 1024 * 1024


@router.post("/ingest", response_model=IngestionResponse)
async def ingest_document(
    file: UploadFile = File(...),
) -> IngestionResponse:
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Uploaded file exceeds the 50 MB limit",
        )

    if not content:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Uploaded file is empty",
        )

    try:
        result = service.ingest(content, file.filename or "uploaded")
    except (ValueError, PdfReadError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    return IngestionResponse(
        document_id=result.document_id,
        checksum=result.checksum,
        source_type=result.source_type,
        chunk_count=result.chunk_count,
        chunks=result.chunks,
        duplicated=result.duplicated,
    )
