class ApplicationException(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)

class DocumentError(Exception):
    """Base class for problems with an uploaded document."""

    status_code = 400


class DocumentValidationError(DocumentError, ValueError):
    """The upload is not acceptable (type, content, encoding)."""

    status_code = 400


class DocumentTooLargeError(DocumentError):
    """The upload exceeds the size limit."""

    status_code = 413


class DocumentLimitError(DocumentError):
    """The document exceeds the page or text limits."""

    status_code = 422


class DocumentParseError(DocumentError):
    """The file could not be read as the type it claims to be."""

    status_code = 422
