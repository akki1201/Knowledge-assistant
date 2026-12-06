from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfReader


class DocumentParseError(Exception):
    """Raised with a user-safe message when a file cannot be read."""


def _read_pdf(handle) -> str:
    return "\n".join(page.extract_text() or "" for page in PdfReader(handle).pages)


def _read_docx(handle) -> str:
    return "\n".join(paragraph.text for paragraph in DocxDocument(handle).paragraphs)


def _read_text(handle) -> str:
    return handle.read().decode("utf-8", errors="ignore")


EXTRACTORS = {".pdf": _read_pdf, ".docx": _read_docx, ".txt": _read_text, ".md": _read_text}


def extract_text(file_field) -> str:
    extractor = EXTRACTORS.get(Path(file_field.name).suffix.lower())
    if extractor is None:
        raise DocumentParseError("Unsupported file type.")
    try:
        with file_field.open("rb") as handle:
            return extractor(handle)
    except Exception as exc:  # parser libraries raise many different error types
        raise DocumentParseError("The file could not be read. It may be corrupted or password-protected.") from exc
