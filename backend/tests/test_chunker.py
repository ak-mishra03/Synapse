import pytest

from app.ingestion.chunker import chunk_pages
from app.ingestion.pdf_extractor import ExtractedPage


def test_chunker_returns_empty_for_blank_pages():
    assert chunk_pages([ExtractedPage(page_number=1, text="  ")]) == []


def test_chunker_applies_overlap():
    page = ExtractedPage(page_number=1, text="one two three four five six seven eight")
    chunks = chunk_pages([page], chunk_size=4, overlap=2)
    assert [chunk.text.split() for chunk in chunks] == [
        ["one", "two", "three", "four"],
        ["three", "four", "five", "six"],
        ["five", "six", "seven", "eight"],
    ]


@pytest.mark.parametrize(
    ("chunk_size", "overlap"),
    [(0, 0), (4, -1), (4, 4)],
)
def test_chunker_rejects_invalid_configuration(chunk_size, overlap):
    with pytest.raises(ValueError):
        chunk_pages(
            [ExtractedPage(page_number=1, text="some words")],
            chunk_size=chunk_size,
            overlap=overlap,
        )
