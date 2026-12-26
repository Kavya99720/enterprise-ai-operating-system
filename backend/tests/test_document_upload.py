import pytest

from app.core.config import settings
from app.core.exceptions import DocumentLimitError, DocumentValidationError
from app.utils import document_extraction
from app.utils.file_validation import validate_document_content


def upload(client, name, content):
    return client.post(
        "/api/v1/documents/upload",
        files={"file": (name, content)},
    )


def test_valid_text_upload_is_accepted(client):
    response = upload(client, "note.txt", b"Fictional note about leave.")

    assert response.status_code == 201
    assert response.json()["status"] == "processed"


def test_file_over_size_limit_returns_413(client, monkeypatch):
    monkeypatch.setattr(settings, "MAX_UPLOAD_BYTES", 100)

    response = upload(client, "big.txt", b"a" * 101)

    assert response.status_code == 413


def test_empty_file_returns_400(client):
    assert upload(client, "empty.txt", b"").status_code == 400


def test_pdf_extension_with_wrong_bytes_returns_400(client):
    assert upload(client, "fake.pdf", b"not a pdf").status_code == 400


def test_docx_extension_with_wrong_bytes_returns_400(client):
    assert upload(client, "fake.docx", b"not a zip").status_code == 400


def test_non_utf8_text_returns_400_with_clear_message(client):
    response = upload(client, "latin.txt", "caf\xe9".encode("latin-1"))

    assert response.status_code == 400
    assert "UTF-8" in response.json()["detail"]


def test_corrupt_pdf_returns_422(client):
    response = upload(client, "broken.pdf", b"%PDF-1.7 this is not valid")

    assert response.status_code == 422


def test_corrupt_docx_returns_422(client):
    response = upload(client, "broken.docx", b"PK\x03\x04 not a real archive")

    assert response.status_code == 422


def test_unsupported_extension_returns_400(client):
    assert upload(client, "run.exe", b"data").status_code == 400


def test_failed_processing_deletes_the_stored_file(
    client, monkeypatch, tmp_path
):
    from app.services import document_service

    deleted = []

    monkeypatch.setattr(
        document_service,
        "delete_document_file",
        lambda path: deleted.append(path),
    )

    def explode(texts):
        raise RuntimeError("embedding failure")

    monkeypatch.setattr(document_service, "generate_embeddings", explode)

    with pytest.raises(RuntimeError):
        # The test client re-raises unhandled server errors by default.
        upload(client, "note.txt", b"Fictional text.")

    assert len(deleted) == 1


def test_validate_content_rejects_nul_bytes_in_text():
    with pytest.raises(DocumentValidationError):
        validate_document_content(".txt", b"abc\x00def")


def test_text_over_character_limit_is_rejected(monkeypatch):
    monkeypatch.setattr(settings, "MAX_EXTRACTED_CHARS", 10)

    with pytest.raises(DocumentLimitError):
        document_extraction.extract_text_from_bytes(
            "a.txt",
            b"x" * 11,
        )
