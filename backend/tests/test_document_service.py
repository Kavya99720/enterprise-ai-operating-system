from pathlib import Path

import pytest

from app.repositories.document_chunk_repository import get_chunks_by_document
from app.services.document_service import create_document_from_file


def test_create_document_from_txt(db_session):
    filename = "test.txt"
    content = b"Enterprise AI TXT extraction test."

    document = create_document_from_file(
        db_session,
        filename,
        content,
    )

    assert document.filename == filename
    assert document.file_type == ".txt"
    assert document.status == "processed"
    assert document.extracted_text == content.decode("utf-8")

    assert Path(document.storage_path).exists()

    chunks = get_chunks_by_document(
        db_session,
        document.id,
    )

    assert len(chunks) == 1
    assert chunks[0].document_id == document.id
    assert chunks[0].chunk_index == 0
    assert chunks[0].content == content.decode("utf-8")

    assert chunks[0].embedding is not None
    assert isinstance(chunks[0].embedding, list)
    assert len(chunks[0].embedding) == 384


def test_create_document_rejects_unsupported_file(db_session):
    filename = "test.exe"
    content = b"unsupported content"

    with pytest.raises(ValueError, match="Unsupported document type"):
        create_document_from_file(
            db_session,
            filename,
            content,
        )