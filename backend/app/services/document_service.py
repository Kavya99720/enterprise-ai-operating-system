import logging

from sqlalchemy.orm import Session

from app.repositories import document_chunk_repository
from app.repositories import document_repository
from app.schemas.document import DocumentCreate
from app.services.embedding_service import generate_embeddings
from app.utils.document_chunking import chunk_text
from app.utils.document_extraction import extract_text_from_bytes
from app.utils.file_storage import delete_document_file, save_document_file
from app.utils.file_validation import (
    validate_document_content,
    validate_document_filename,
)


logger = logging.getLogger(__name__)


def create_document(
    db: Session,
    document_data: DocumentCreate,
):
    return document_repository.create_document(
        db,
        document_data,
    )


def create_document_from_file(
    db: Session,
    filename: str,
    content: bytes,
):
    # Validation happens before anything is written to disk or the database.
    file_type = validate_document_filename(filename)
    validate_document_content(file_type, content)

    storage_path = save_document_file(
        filename,
        content,
    )

    try:
        document_data = DocumentCreate(
            filename=filename[-255:],
            file_type=file_type,
            storage_path=storage_path,
            extracted_text=None,
        )

        document = document_repository.create_document(
            db,
            document_data,
        )

    except Exception:
        db.rollback()
        delete_document_file(storage_path)
        raise

    try:
        document_repository.update_document(
            db,
            document,
            status="processing",
        )

        extracted_text = extract_text_from_bytes(
            filename,
            content,
        )

        document = document_repository.update_document(
            db,
            document,
            extracted_text=extracted_text,
        )

        chunks = chunk_text(extracted_text)

        embeddings = generate_embeddings(chunks)

        document_chunk_repository.create_chunks(
            db,
            document.id,
            chunks,
            embeddings,
        )

        document = document_repository.update_document(
            db,
            document,
            status="processed",
        )

        return document

    except Exception as exc:
        logger.warning(
            "Document %s failed to process (%s).",
            document.id,
            type(exc).__name__,
        )

        # The session may be in a failed state; reset it before recording
        # the failure.
        db.rollback()

        # The stored file is deleted on failure; the row is kept with
        # status "failed" so the failure is visible.
        delete_document_file(storage_path)

        try:
            document_repository.update_document(
                db,
                document,
                status="failed",
            )
        except Exception:
            db.rollback()
            logger.exception(
                "Could not mark document %s as failed.",
                document.id,
            )

        raise


def get_document(
    db: Session,
    document_id: int,
):
    return document_repository.get_document(
        db,
        document_id,
    )


def get_documents(
    db: Session,
):
    return document_repository.get_documents(db)
