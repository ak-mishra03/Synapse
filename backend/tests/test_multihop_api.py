from fastapi.testclient import TestClient

from app.api import routes
from app.main import app


client = TestClient(app)


def test_multihop_endpoint_returns_paths_and_relation_disclaimer(monkeypatch):
    node_a = {
        "entity_id": "method:bert",
        "name": "BERT",
        "category": "method",
        "mention_count": 2,
        "evidence": [{
            "paper_id": "paper-1",
            "paper_title": "Example paper",
            "passage_id": "passage-1",
            "page_number": 2,
            "excerpt": "BERT and SQuAD are discussed.",
        }],
    }
    node_b = {
        "entity_id": "dataset:squad",
        "name": "SQuAD",
        "category": "dataset",
        "mention_count": 2,
        "evidence": node_a["evidence"],
    }
    edge = {
        "source": "method:bert",
        "target": "dataset:squad",
        "relation": "CO_OCCURS_WITH",
        "cooccurrence_count": 1,
        "evidence": [{
            "paper_id": "paper-1",
            "passage_id": "passage-1",
            "page_number": 2,
        }],
    }
    payload = {
        "query_entities": [{
            "entity_id": "method:bert",
            "name": "BERT",
            "category": "method",
            "source": "query",
        }],
        "paths": [{
            "nodes": [node_a, node_b],
            "edges": [edge],
            "hop_count": 1,
            "score": 1.01,
            "seed_entity_id": "method:bert",
            "seed_source": "query",
            "seed_retrieval_rank": None,
            "seed_passage_ids": [],
            "edge_support_count": 1,
        }],
        "note": "Edges mean same-passage co-occurrence only.",
    }
    monkeypatch.setattr(routes, "search_multihop", lambda *args, **kwargs: payload)

    response = client.post(
        "/search/multihop",
        json={"query": "BERT", "top_k": 5, "max_hops": 2},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["paths"][0]["hop_count"] == 1
    assert result["paths"][0]["edges"][0]["evidence"][0]["page_number"] == 2
    assert result["query_entities"][0]["source"] == "query"
    assert "co-occurrence" in result["note"]
