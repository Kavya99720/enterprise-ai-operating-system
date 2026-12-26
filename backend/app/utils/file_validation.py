from pathlib import Path

from app.core.exceptions import DocumentValidationError


ALLOWED_DOCUMENT_EXTENSIONS = {
    ".txt",
    ".pdf",
    ".docx",
}

PDF_MAGIC = b"%PDF"
ZIP_MAGIC = b"PK\x03\x04"


def validate_document_filename(filename: str) -> str:
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise DocumentValidationError(
            "Unsupported document type. Allowed types: TXT, PDF, DOCX."
        )

    return extension


def validate_document_content(
    extension: str,
    content: bytes,
) -> None:
    """Check that the bytes look like the type the extension claims.

    This is a cheap sanity check, not a security boundary: it only looks at
    the first bytes of the file.
    """
    if not content:
        raise DocumentValidationError("The uploaded file is empty.")

    if extension == ".pdf" and not content.startswith(PDF_MAGIC):
        raise DocumentValidationError(
            "The file has a .pdf extension but is not a PDF document."
        )

    if extension == ".docx" and not content.startswith(ZIP_MAGIC):
        raise DocumentValidationError(
            "The file has a .docx extension but is not a DOCX document."
        )

    if extension == ".txt" and b"\x00" in content:
        raise DocumentValidationError(
            "The file has a .txt extension but contains binary data."
        )
