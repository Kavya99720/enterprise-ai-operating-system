import logging
import re
from pathlib import Path
from uuid import uuid4


logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[3]
DOCUMENT_STORAGE_DIR = BASE_DIR / "backend" / "storage" / "documents"

_UNSAFE_CHARACTERS = re.compile(r"[^A-Za-z0-9._-]")


def _safe_filename(filename: str) -> str:
    name = _UNSAFE_CHARACTERS.sub("_", Path(filename).name)

    return name[-100:] or "document"


def save_document_file(
    filename: str,
    content: bytes,
) -> str:
    DOCUMENT_STORAGE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    unique_filename = f"{uuid4().hex}_{_safe_filename(filename)}"

    file_path = DOCUMENT_STORAGE_DIR / unique_filename

    file_path.write_bytes(content)

    return str(
        file_path.relative_to(BASE_DIR)
    )


def delete_document_file(storage_path: str) -> None:
    """Delete a stored upload. Never raises; never leaves the storage dir."""
    try:
        file_path = (BASE_DIR / storage_path).resolve()

        if DOCUMENT_STORAGE_DIR.resolve() not in file_path.parents:
            logger.warning(
                "Refused to delete a file outside the storage directory."
            )
            return

        file_path.unlink(missing_ok=True)

    except OSError as exc:
        logger.warning(
            "Could not delete a stored upload (%s).",
            type(exc).__name__,
        )
