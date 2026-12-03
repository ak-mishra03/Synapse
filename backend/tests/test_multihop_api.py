from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api import routes
from app.main import app


client = TestClient(app)


def test_multihop_endpoint_returns_paths_and_relation_disclaimer(monkeypatch):
    hit = SimpleNamespace(
        passage_id="passage-1",
        paper_id="paper-1",
        paper_title="Example paper",
        text="BERT and SQuAD are discussed.",
        page_number=2,
        score=0.03,
        keyword_rank=1,
        semantic_rank=1,
        retrieval_sources=["keyword", "semantic"],
    )
    node_a = {"entity_id": "method:bert", "name": "BERT", "category": "method"}
    node_b = {"entity_id": "dataset:squad", "name": "SQuAD", "category": "dataset"}
    evidence = [{"paper_id": "paper-1", "passage_id": "passage-1", "page_number": 2}]
    edge = {
        "source": node_a,
        "target": node_b,
        "relation": "CO_OCCURS_WITH",
        "cooccurrence_count": 1,
        "evidence": evidence,
    }
    path = {
        "seed_entity_id": "method:bert",
        "target_entity_id": "dataset:imagenet",
        "nodes": [node_a, node_b, {
            "entity_id": "dataset:imagenet", "name": "ImageNet", "category": "dataset"
        }],
        "edges": [edge, {
            "source": node_b,
            "target": {"entity_id": "dataset:imagenet", "name": "ImageNet", "category": "dataset"},
            "relation": "CO_OCCURS_WITH",
            "cooccurrence_count": 1,
            "evidence": evidence,
        }],
        "hops": 2,
        "support_score": 2.0,
        "minimum_edge_support": 1,
    }
    result = SimpleNamespace(
        seed_entities=[node_a],
        seed_passages=[hit],
        direct_connections=[edge],
        paths=[path],
    )
    monkeypatch.setattr(routes, "search_multihop", lambda *args, **kwargs: result)

    response = client.post(
        "/search/multihop",
        json={"query": "BERT", "top_k": 5, "max_hops": 3, "max_paths": 10},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["paths"][0]["hops"] == 2
    assert payload["seed_passages"][0]["page_number"] == 2
    assert payload["paths"][0]["edges"][1]["evidence"][0]["passage_id"] == "passage-1"
    assert "does not establish" in payload["relation_note"]
