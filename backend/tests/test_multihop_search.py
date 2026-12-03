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
