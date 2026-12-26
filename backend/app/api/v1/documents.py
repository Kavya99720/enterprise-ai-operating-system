from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import DocumentError, DocumentTooLargeError
from app.schemas.document import DocumentCreate, DocumentResponse
from app.services import document_service


router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)

READ_CHUNK_BYTES = 64 * 1024


async def _read_limited(file: UploadFile) -> bytes:
    """Read the upload in chunks and stop as soon as the limit is passed.

    Note: the web framework may already have spooled the upload to a
    temporary file before this runs, so this protects application memory,
    not temporary disk space.
    """
    limit = settings.MAX_UPLOAD_BYTES
    parts: list[bytes] = []
    total = 0

    while True:
        part = await file.read(READ_CHUNK_BYTES)

        if not part:
            break

        total += len(part)

        if total > limit:
            raise DocumentTooLargeError(
                f"The file is larger than the {limit // (1024 * 1024)} MB "
                "limit."
            )

        parts.append(part)

    return b"".join(parts)


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_document(
    document_data: DocumentCreate,
    db: Session = Depends(get_db),
):
    return document_service.create_document(
        db,
        document_data,
    )


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must have a filename.",
        )

    try:
        content = await _read_limited(file)

        return document_service.create_document_from_file(
            db,
            file.filename,
            content,
        )

    except DocumentError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=list[DocumentResponse],
)
def get_documents(
    db: Session = Depends(get_db),
):
    return document_service.get_documents(db)


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
):
    document = document_service.get_document(
        db,
        document_id,
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return document