import re
from dataclasses import dataclass

from app.ingestion.pdf_extractor import ExtractedPage


@dataclass(frozen=True)
class TextChunk:
    text: str
    page_number: int
    chunk_index: int


_REFERENCE_HEADING = re.compile(
    r"^\s*(references|bibliography|works cited|literature cited)\s*[:.]?\s*$",
    re.IGNORECASE,
)


def _text_before_references(text: str) -> tuple[str, bool]:
    """Return page text before a standalone references heading, if present."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if _REFERENCE_HEADING.match(line):
            return "\n".join(lines[:index]), True
    return text, False


def _split_into_units(text: str) -> list[str]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    return paragraphs


def chunk_pages(
    pages: list[ExtractedPage],
    chunk_size: int = 220,
    overlap: int = 40,
) -> list[TextChunk]:
    """Create word-bounded chunks, preserving pages and excluding reference sections."""
    if chunk_size < 1:
        raise ValueError("chunk_size must be at least 1.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size.")

    chunks: list[TextChunk] = []
    chunk_index = 0
    step = chunk_size - overlap
    in_references = False

    for page in pages:
        if in_references:
            break
        page_text, starts_references = _text_before_references(page.text)
        if starts_references:
            in_references = True
        words = " ".join(_split_into_units(page_text)).split()
        if not words:
            continue
        for start in range(0, len(words), step):
            segment = words[start : start + chunk_size]
            if not segment:
                continue
            chunks.append(
                TextChunk(
                    text=" ".join(segment),
                    page_number=page.page_number,
                    chunk_index=chunk_index,
                )
            )
            chunk_index += 1
            if start + chunk_size >= len(words):
                break

    return chunks
