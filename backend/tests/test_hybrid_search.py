from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app
from app.retrieval.hybrid import reciprocal_rank_fusion


def make_hit(passage_id, title):
    return SimpleNamespace(
        passage_id=passage_id,
        paper_id=f"paper-{passage_id}",
        paper_title=title,
        text=f"Evidence passage {passage_id}",
        page_number=1,
        score=0.9,
    )


def test_rrf_promotes_passages_ranked_by_both_retrievers():
    keyword_hits = [
        make_hit("shared", "Shared evidence"),
        make_hit("keyword-only", "Keyword evidence"),
    ]
    semantic_hits = [
        make_hit("shared", "Shared evidence"),
        make_hit("semantic-only", "Semantic evidence"),
    ]

    results = reciprocal_rank_fusion(
        keyword_hits,
        semantic_hits,
        top_k=3,
        rank_constant=60,
    )

    assert results[0].passage_id == "shared"
    assert results[0].keyword_rank == 1
    assert results[0].semantic_rank == 1
    assert results[0].retrieval_sources == ["keyword", "semantic"]
    assert results[0].score == 2 / 61
    assert {result.passage_id for result in results} == {
        "shared",
        "keyword-only",
        "semantic-only",
    }


def test_rrf_keeps_single_retriever_candidates_and_respects_top_k():
    results = reciprocal_rank_fusion(
        [make_hit("one", "One"), make_hit("two", "Two")],
        [],
        top_k=1,
    )

    assert len(results) == 1
    assert results[0].passage_id == "one"
    assert results[0].keyword_rank == 1
    assert results[0].semantic_rank is None
    assert results[0].retrieval_sources == ["keyword"]


def test_rrf_rejects_invalid_rank_constant():
    import pytest

    with pytest.raises(ValueError):
        reciprocal_rank_fusion([], [], rank_constant=0)


def test_hybrid_search_endpoint(monkeypatch):
    import app.api.routes as routes_module
    from app.retrieval.hybrid import HybridHit

    monkeypatch.setattr(
        routes_module,
        "search_hybrid",
        lambda query, store, top_k: [
            HybridHit(
                passage_id="passage-1",
                paper_id="paper-1",
                paper_title="Graph Research",
                text="Graph neural networks learn node representations.",
                page_number=3,
                score=0.032,
                keyword_rank=1,
                semantic_rank=2,
                retrieval_sources=["keyword", "semantic"],
            )
        ],
    )
    client = TestClient(app)

    response = client.post(
        "/search/hybrid",
        json={"query": "How do graph models represent nodes?", "top_k": 5},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["retrieval_method"] == "hybrid_rrf"
    assert payload["fusion_method"] == "Reciprocal Rank Fusion"
    assert payload["results"][0]["paper_title"] == "Graph Research"
    assert payload["results"][0]["page_number"] == 3
    assert payload["results"][0]["retrieval_sources"] == ["keyword", "semantic"]
