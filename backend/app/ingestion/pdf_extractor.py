from dataclasses import dataclass
from pathlib import Path
import re

import fitz


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    text: str


@dataclass(frozen=True)
class ExtractedPaper:
    title: str
    authors: str | None
    page_count: int
    pages: list[ExtractedPage]


class PDFExtractionError(ValueError):
    """Raised when a PDF cannot be read or contains no extractable text."""


def _fallback_title(filename: str | None, pages: list[ExtractedPage]) -> str:
    if filename:
        stem = Path(filename).stem
        cleaned = re.sub(r"[_-]+", " ", stem).strip()
        if cleaned:
            return cleaned
    for page in pages[:2]:
        for line in page.text.splitlines():
            candidate = line.strip()
            if 5 <= len(candidate) <= 180:
                return candidate
    return "Untitled research paper"


def extract_pdf(data: bytes, filename: str | None = None) -> ExtractedPaper:
    """Extract page text and PDF metadata, using the filename as a title fallback."""
    if not data.startswith(b"%PDF-"):
        raise PDFExtractionError("The uploaded file is not a valid PDF.")

    try:
        document = fitz.open(stream=data, filetype="pdf")
    except (fitz.FileDataError, ValueError) as exc:
        raise PDFExtractionError("The PDF could not be opened.") from exc

    try:
        if document.page_count == 0:
            raise PDFExtractionError("The PDF contains no pages.")

        metadata = document.metadata or {}
        pages = [
            ExtractedPage(page_number=index + 1, text=page.get_text("text").strip())
            for index, page in enumerate(document)
        ]
        if not any(page.text for page in pages):
            raise PDFExtractionError(
                "No selectable text was found. Scanned PDFs need OCR, which is not included yet."
            )

        metadata_title = (metadata.get("title") or "").strip()
        if metadata_title.casefold() in {"untitled", "untitled document", "untitled research paper"}:
            metadata_title = ""
        title = metadata_title or _fallback_title(filename, pages)
        authors = (metadata.get("author") or "").strip() or None
        return ExtractedPaper(
            title=title,
            authors=authors,
            page_count=document.page_count,
            pages=pages,
        )
    finally:
        document.close()
