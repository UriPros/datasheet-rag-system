"""Errors the user must see.

Every module in rag/ raises these, and the interface catches LSDatasheetError to show the
message: one except covers every error, even the ones added later.
"""


class LSDatasheetError(Exception):
    """Base class for every error that the interface shows to the user."""


class NotAPDFError(LSDatasheetError):
    """The file is not a valid PDF."""


class NoTextError(LSDatasheetError):
    """The PDF has no extractable text (a scanned, image-only PDF)."""


class TooManyDocumentsError(LSDatasheetError):
    """MAX_DOCUMENTS PDFs are already loaded: the user must remove one first."""


class LLMError(LSDatasheetError):
    """Ollama is not running, or the model is not downloaded."""


class EmbeddingModelError(LSDatasheetError):
    """The embedding model cannot be loaded (not downloaded yet and no internet)."""