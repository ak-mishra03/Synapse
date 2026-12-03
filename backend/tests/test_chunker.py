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



def test_chunker_stops_at_references_heading_and_skips_following_pages():
    pages = [
        ExtractedPage(
            page_number=1,
            text="This study examines mobile learning.\n\nThe findings show improved access.\n\nReferences\nSmith (2020). Mobile learning.",
        ),
        ExtractedPage(page_number=2, text="Jones (2021). Learning with phones."),
    ]
    chunks = chunk_pages(pages, chunk_size=100, overlap=10)
    combined = " ".join(chunk.text for chunk in chunks)
    assert "This study examines mobile learning." in combined
    assert "The findings show improved access." in combined
    assert "Smith (2020)" not in combined
    assert "Jones (2021)" not in combined
