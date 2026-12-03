from fastapi.testclient import TestClient

from app.ingestion.chunker import TextChunk
from app.ingestion.pdf_extractor import ExtractedPaper
from app.main import app
from app.retrieval.bm25 import search_keyword
from app.storage.memory import paper_store

client = TestClient(app)


def seed_papers():
    paper_store._papers.clear()
    samples = [
        ("Transformer Study", "transformer architecture attention encoder"),
        ("Graph Study", "graph convolution node message passing"),
        ("Search Study", "scientific retrieval passage ranking index"),
    ]
    for title, text in samples:
        extracted = ExtractedPaper(
            title=title,
            authors=None,
            page_count=1,
            pages=[],
        )
        paper_store.add_paper(
            filename=f"{title.lower().replace(' ', '-')}.pdf",
            extracted=extracted,
            chunks=[TextChunk(text=text, page_number=1, chunk_index=0)],
        )


def test_bm25_returns_relevant_passage_first():
    seed_papers()
    hits = search_keyword("transformer attention", paper_store, top_k=3)
    assert hits
    assert hits[0].paper_title == "Transformer Study"
    assert hits[0].score > 0


def test_bm25_returns_no_hits_for_unknown_terms():
    seed_papers()
    assert search_keyword("qzxvnonexistent", paper_store) == []


def test_keyword_search_endpoint():
    seed_papers()
    response = client.post(
        "/search/keyword",
        json={"query": "graph convolution", "top_k": 3},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["retrieval_method"] == "BM25"
    assert payload["results"][0]["paper_title"] == "Graph Study"
    assert payload["results"][0]["page_number"] == 1
