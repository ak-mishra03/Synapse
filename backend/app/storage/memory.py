from dataclasses import dataclass, field
from uuid import uuid4

from app.ingestion.chunker import TextChunk
from app.ingestion.pdf_extractor import ExtractedPaper


@dataclass
class StoredPassage:
    passage_id: str
    paper_id: str
    text: str
    page_number: int
    chunk_index: int


@dataclass
class StoredPaper:
    paper_id: str
    title: str
    authors: str | None
    filename: str
    page_count: int
    passages: list[StoredPassage] = field(default_factory=list)


class InMemoryPaperStore:
    """Simple process-local store for the first prototype milestone."""

    def __init__(self) -> None:
        self._papers: dict[str, StoredPaper] = {}

    def add_paper(
        self,
        filename: str,
        extracted: ExtractedPaper,
        chunks: list[TextChunk],
    ) -> StoredPaper:
        paper_id = str(uuid4())
        passages = [
            StoredPassage(
                passage_id=str(uuid4()),
                paper_id=paper_id,
                text=chunk.text,
                page_number=chunk.page_number,
                chunk_index=chunk.chunk_index,
            )
            for chunk in chunks
        ]
        paper = StoredPaper(
            paper_id=paper_id,
            title=extracted.title,
            authors=extracted.authors,
            filename=filename,
            page_count=extracted.page_count,
            passages=passages,
        )
        self._papers[paper_id] = paper
        return paper

    def get_paper(self, paper_id: str) -> StoredPaper | None:
        return self._papers.get(paper_id)

    def list_papers(self) -> list[StoredPaper]:
        return list(self._papers.values())


paper_store = InMemoryPaperStore()
