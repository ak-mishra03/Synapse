from dataclasses import dataclass
from io import BytesIO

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


def extract_pdf(data: bytes) -> ExtractedPaper:
    """Extract page text and basic metadata from PDF bytes."""
    if not data.startswith(b"%PDF-"):
        raise PDFExtractionError("The uploaded file is not a valid PDF.")

    try:
        document = fitz.open(stream=BytesIO(data), filetype="pdf")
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

        title = (metadata.get("title") or "").strip() or "Untitled research paper"
        authors = (metadata.get("author") or "").strip() or None
        return ExtractedPaper(
            title=title,
            authors=authors,
            page_count=document.page_count,
            pages=pages,
        )
    finally:
        document.close()
