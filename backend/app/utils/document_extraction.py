import logging
import zipfile
from io import BytesIO
from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfReader

from app.core.config import settings
from app.core.exceptions import (
    DocumentError,
    DocumentLimitError,
    DocumentParseError,
    DocumentValidationError,
)


logger = logging.getLogger(__name__)

# Guard against zip bombs: total uncompressed size of a DOCX archive.
MAX_DOCX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024


def _clean(text: str) -> str:
    # PostgreSQL TEXT columns cannot store NUL characters.
    return text.replace("\x00", "")


def _check_text_length(length: int) -> None:
    if length > settings.MAX_EXTRACTED_CHARS:
        raise DocumentLimitError(
            "The document contains more than "
            f"{settings.MAX_EXTRACTED_CHARS:,} characters of text."
        )


def extract_text_from_bytes(
    filename: str,
    content: bytes,
) -> str:
    extension = Path(filename).suffix.lower()

    if extension == ".txt":
        text = _extract_txt_text(content)
    elif extension == ".pdf":
        text = _extract_pdf_text(content)
    elif extension == ".docx":
        text = _extract_docx_text(content)
    else:
        raise DocumentValidationError(
            "Unsupported document type. Allowed types: TXT, PDF, DOCX."
        )

    text = _clean(text)
    _check_text_length(len(text))

    return text


def _extract_txt_text(content: bytes) -> str:
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise DocumentValidationError(
            "Text files must be UTF-8 encoded. Re-save the file as UTF-8 "
            "and upload it again."
        ) from exc


def _extract_pdf_text(content: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(content))

        if reader.is_encrypted:
            raise DocumentParseError(
                "Encrypted PDF files are not supported."
            )

        page_count = len(reader.pages)

        if page_count > settings.MAX_PDF_PAGES:
            raise DocumentLimitError(
                f"The PDF has {page_count} pages; the limit is "
                f"{settings.MAX_PDF_PAGES}."
            )

        pages = []
        total_length = 0

        for page in reader.pages:
            text = page.extract_text()

            if text:
                pages.append(text)
                total_length += len(text)
                _check_text_length(total_length)

        return "\n\n".join(pages)

    except DocumentError:
        raise
    except Exception as exc:
        logger.warning(
            "PDF extraction failed (%s).",
            type(exc).__name__,
        )
        raise DocumentParseError(
            "The PDF file could not be read."
        ) from exc


def _extract_docx_text(content: bytes) -> str:
    try:
        with zipfile.ZipFile(BytesIO(content)) as archive:
            uncompressed = sum(
                info.file_size
                for info in archive.infolist()
            )

        if uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
            raise DocumentLimitError(
                "The DOCX file expands to more than "
                f"{MAX_DOCX_UNCOMPRESSED_BYTES // (1024 * 1024)} MB."
            )

        document = DocxDocument(BytesIO(content))

        paragraphs = []
        total_length = 0

        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                paragraphs.append(paragraph.text)
                total_length += len(paragraph.text)
                _check_text_length(total_length)

        return "\n".join(paragraphs)

    except DocumentError:
        raise
    except Exception as exc:
        logger.warning(
            "DOCX extraction failed (%s).",
            type(exc).__name__,
        )
        raise DocumentParseError(
            "The DOCX file could not be read."
        ) from exc
