from types import SimpleNamespace

from app.retrieval import multihop


def make_store():
    passages = [
        SimpleNamespace(
            passage_id="passage-1",
            page_number=2,
            text="BERT was evaluated using the SQuAD dataset.",
        ),
        SimpleNamespace(
            passage_id="passage-2",
            page_number=7,
            text="SQuAD and ImageNet are benchmark datasets used in this comparison.",
        ),
    ]
    paper = SimpleNamespace(
        paper_id="paper-1",
        title="Evidence paths in research",
        passages=passages,
    )
    return SimpleNamespace(list_papers=lambda: [paper])


def test_multihop_search_returns_path_with_evidence(monkeypatch):
    monkeypatch.setattr(multihop, "search_hybrid", lambda *args, **kwargs: [])
    result = multihop.search_multihop(
        "BERT",
        make_store(),
        top_k=5,
        max_hops=3,
        max_paths=10,
    )

    assert [item["name"] for item in result.seed_entities] == ["BERT"]
    path = next(
        item for item in result.paths
        if [node["name"] for node in item["nodes"]] == ["BERT", "SQuAD", "ImageNet"]
    )
    assert path["hops"] == 2
    assert [edge["relation"] for edge in path["edges"]] == [
        "CO_OCCURS_WITH", "CO_OCCURS_WITH"
    ]
    assert path["edges"][0]["evidence"][0]["passage_id"] == "passage-1"
    assert path["edges"][1]["evidence"][0]["passage_id"] == "passage-2"
    assert path["edges"][0]["evidence"][0]["page_number"] == 2
    assert path["edges"][1]["evidence"][0]["page_number"] == 7


def test_multihop_falls_back_to_entities_in_seed_passages(monkeypatch):
    hit = SimpleNamespace(
        passage_id="seed-passage",
        paper_id="paper-1",
        paper_title="Evidence paths in research",
        text="BERT and SQuAD are mentioned in this passage.",
        page_number=3,
        score=0.03,
        keyword_rank=1,
        semantic_rank=2,
        retrieval_sources=["keyword", "semantic"],
    )
    monkeypatch.setattr(multihop, "search_hybrid", lambda *args, **kwargs: [hit])
    result = multihop.search_multihop(
        "find a model and dataset",
        make_store(),
        top_k=5,
        max_hops=2,
        max_paths=5,
    )

    assert {item["name"] for item in result.seed_entities} == {"BERT", "SQuAD"}
    assert result.seed_passages == [hit]


def test_multihop_returns_empty_paths_for_unknown_entities(monkeypatch):
    monkeypatch.setattr(multihop, "search_hybrid", lambda *args, **kwargs: [])
    result = multihop.search_multihop(
        "a topic absent from the lexicon",
        make_store(),
    )
    assert result.seed_entities == []
    assert result.direct_connections == []
    assert result.paths == []


def test_multihop_endpoint_returns_typed_evidence_paths(monkeypatch):
    from fastapi.testclient import TestClient

    import app.api.routes as routes_module
    from app.main import app
    from app.retrieval.multihop import MultiHopResult

    seed = {"entity_id": "method:bert", "name": "BERT", "category": "method"}
    target = {"entity_id": "dataset:squad", "name": "SQuAD", "category": "dataset"}
    connection = {
        "source": seed,
        "target": target,
        "relation": "CO_OCCURS_WITH",
        "cooccurrence_count": 2,
        "evidence": [{
            "paper_id": "paper-1",
            "passage_id": "passage-1",
            "page_number": 2,
        }],
    }
    path = {
        "seed_entity_id": "method:bert",
        "target_entity_id": "dataset:squad",
        "nodes": [seed, target, {"entity_id": "concept:knowledge-graph", "name": "Knowledge Graph", "category": "concept"}],
        "edges": [connection, {
            "source": target,
            "target": {"entity_id": "concept:knowledge-graph", "name": "Knowledge Graph", "category": "concept"},
            "relation": "CO_OCCURS_WITH",
            "cooccurrence_count": 1,
            "evidence": [{
                "paper_id": "paper-2",
                "passage_id": "passage-2",
                "page_number": 6,
            }],
        }],
        "hops": 2,
        "support_score": 3.0,
        "minimum_edge_support": 1,
    }
    monkeypatch.setattr(
        routes_module,
        "search_multihop",
        lambda *args, **kwargs: MultiHopResult(
            seed_entities=[seed],
            seed_passages=[],
            direct_connections=[connection],
            paths=[path],
        ),
    )

    response = TestClient(app).post(
        "/search/multihop",
        json={"query": "BERT", "top_k": 5, "max_hops": 3, "max_paths": 10},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["retrieval_method"] == "hybrid_rrf_plus_graph_traversal"
    assert payload["paths"][0]["hops"] == 2
    assert payload["paths"][0]["edges"][1]["evidence"][0]["page_number"] == 6
    assert "does not establish" in payload["relation_note"]


def test_multihop_endpoint_validates_path_limits():
    from fastapi.testclient import TestClient

    from app.main import app

    response = TestClient(app).post(
        "/search/multihop",
        json={"query": "BERT", "top_k": 5, "max_hops": 5, "max_paths": 10},
    )
    assert response.status_code == 422


def test_multihop_api_endpoint_serializes_seed_and_path_evidence(monkeypatch):
    from fastapi.testclient import TestClient

    import app.api.routes as routes_module
    from app.main import app
    from app.retrieval.multihop import MultiHopResult

    bert = {"entity_id": "method:bert", "name": "BERT", "category": "method"}
    squad = {"entity_id": "dataset:squad", "name": "SQuAD", "category": "dataset"}
    evidence = [{
        "paper_id": "paper-1",
        "passage_id": "passage-1",
        "page_number": 4,
    }]
    connection = {
        "source": bert,
        "target": squad,
        "relation": "CO_OCCURS_WITH",
        "cooccurrence_count": 2,
        "evidence": evidence,
    }
    path = {
        "seed_entity_id": "method:bert",
        "target_entity_id": "dataset:squad",
        "nodes": [bert, squad, {
            "entity_id": "concept:knowledge-graph",
            "name": "Knowledge Graph",
            "category": "concept",
        }],
        "edges": [connection, {
            "source": squad,
            "target": {
                "entity_id": "concept:knowledge-graph",
                "name": "Knowledge Graph",
                "category": "concept",
            },
            "relation": "CO_OCCURS_WITH",
            "cooccurrence_count": 1,
            "evidence": [{
                "paper_id": "paper-2",
                "passage_id": "passage-2",
                "page_number": 8,
            }],
        }],
        "hops": 2,
        "support_score": 3.0,
        "minimum_edge_support": 1,
    }
    monkeypatch.setattr(
        routes_module,
        "search_multihop",
        lambda *args, **kwargs: MultiHopResult(
            seed_entities=[bert],
            seed_passages=[],
            direct_connections=[connection],
            paths=[path],
        ),
    )

    response = TestClient(app).post(
        "/search/multihop",
        json={"query": "BERT", "top_k": 5, "max_hops": 3, "max_paths": 10},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["retrieval_method"] == "hybrid_rrf_plus_graph_traversal"
    assert payload["seed_entities"][0]["name"] == "BERT"
    assert payload["paths"][0]["hops"] == 2
    assert payload["paths"][0]["edges"][1]["evidence"][0]["page_number"] == 8
    assert "does not establish" in payload["relation_note"]


def test_multihop_api_rejects_excessive_hop_limit():
    from fastapi.testclient import TestClient

    from app.main import app

    response = TestClient(app).post(
        "/search/multihop",
        json={"query": "BERT", "top_k": 5, "max_hops": 5, "max_paths": 10},
    )
    assert response.status_code == 422
