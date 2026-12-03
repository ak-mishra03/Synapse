import numpy as np
from fastapi.testclient import TestClient

from app.ingestion.chunker import TextChunk
from app.ingestion.pdf_extractor import ExtractedPaper
from app.main import app
from app.retrieval.semantic import SemanticSearchEngine
from app.storage.memory import paper_store


class FakeEmbeddingModel:
    """Small deterministic encoder so tests never download a model."""

    def encode(self, texts, **kwargs):
        vectors = []
        for text in texts:
            lowered = text.lower()
            vector = np.zeros(3, dtype="float32")
            if any(term in lowered for term in ("attention", "transformer")):
                vector[0] += 1
            if any(term in lowered for term in ("graph", "node", "convolution")):
                vector[1] += 1
            if any(term in lowered for term in ("retrieval", "search", "ranking")):
                vector[2] += 1
            if not np.any(vector):
                vector[0] = 1
            norm = np.linalg.norm(vector)
            vectors.append(vector / norm)
        return np.asarray(vectors, dtype="float32")


def seed_semantic_papers():
    paper_store._papers.clear()
    samples = [
        ("Transformer Paper", "Transformer attention improves encoder representations.", 2),
        ("Graph Paper", "Graph convolution updates each node representation.", 4),
        ("Search Paper", "Scientific retrieval ranks relevant passages.", 7),
    ]
    for title, text, page_number in samples:
        extracted = ExtractedPaper(
            title=title,
            authors=None,
            page_count=page_number,
            pages=[],
        )
        paper_store.add_paper(
            filename=f"{title.lower().replace(' ', '-')}.pdf",
            extracted=extracted,
            chunks=[TextChunk(text=text, page_number=page_number, chunk_index=0)],
        )


def test_semantic_search_ranks_by_embedding_similarity():
    seed_semantic_papers()
    engine = SemanticSearchEngine(model=FakeEmbeddingModel())

    hits = engine.search("attention transformer", paper_store, top_k=2)

    assert hits
    assert hits[0].paper_title == "Transformer Paper"
    assert hits[0].page_number == 2
    assert hits[0].score > 0.99


def test_semantic_search_returns_empty_for_empty_store():
    paper_store._papers.clear()
    engine = SemanticSearchEngine(model=FakeEmbeddingModel())

    assert engine.search("anything", paper_store) == []


def test_semantic_search_rebuilds_after_new_passage_is_added():
    paper_store._papers.clear()
    engine = SemanticSearchEngine(model=FakeEmbeddingModel())
    assert engine.search("graph node", paper_store) == []

    extracted = ExtractedPaper(
        title="New Graph Paper",
        authors=None,
        page_count=3,
        pages=[],
    )
    paper_store.add_paper(
        filename="new-graph-paper.pdf",
        extracted=extracted,
        chunks=[TextChunk(text="Graph node embeddings.", page_number=3, chunk_index=0)],
    )

    hits = engine.search("graph node", paper_store)
    assert hits[0].paper_title == "New Graph Paper"


def test_semantic_search_endpoint(monkeypatch):
    seed_semantic_papers()
    import app.retrieval.semantic as semantic_module

    monkeypatch.setattr(
        semantic_module,
        "semantic_search_engine",
        SemanticSearchEngine(model=FakeEmbeddingModel()),
    )
    client = TestClient(app)

    response = client.post(
        "/search/semantic",
        json={"query": "transformer attention", "top_k": 3},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["retrieval_method"] == "semantic"
    assert payload["results"][0]["paper_title"] == "Transformer Paper"
    assert payload["results"][0]["page_number"] == 2
    assert payload["results"][0]["passage_id"]
