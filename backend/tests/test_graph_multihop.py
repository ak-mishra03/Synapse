from types import SimpleNamespace

from app.graph.multihop import search_multihop


def sample_store():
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


def test_multihop_returns_two_hop_path_with_page_evidence():
    result = search_multihop(
        "BERT",
        sample_store(),
        top_k=10,
        max_hops=2,
        candidate_hits=[],
    )
    path = next(
        item for item in result["paths"]
        if [node["name"] for node in item["nodes"]] == ["BERT", "SQuAD", "ImageNet"]
    )

    assert path["hop_count"] == 2
    assert path["edges"][0]["relation"] == "CO_OCCURS_WITH"
    assert path["edges"][0]["evidence"][0]["passage_id"] == "passage-1"
    assert path["edges"][0]["evidence"][0]["page_number"] == 2
    assert path["edges"][1]["evidence"][0]["passage_id"] == "passage-2"
    assert path["edges"][1]["evidence"][0]["page_number"] == 7


def test_multihop_uses_retrieved_passage_entities_when_query_has_no_seed():
    hit = SimpleNamespace(
        passage_id="retrieved-1",
        text="BERT and SQuAD are mentioned in this passage.",
    )
    result = search_multihop(
        "find a model and dataset",
        sample_store(),
        top_k=5,
        max_hops=2,
        candidate_hits=[hit],
    )

    assert {item["name"] for item in result["query_entities"]} == {"BERT", "SQuAD"}
    assert all(item["source"] == "retrieved_passage" for item in result["query_entities"])
    assert "retrieved-1" in {
        passage_id for path in result["paths"] for passage_id in path["seed_passage_ids"]
    }


def test_multihop_returns_empty_when_no_query_entities_or_retrieved_hits():
    result = search_multihop(
        "a term outside the current vocabulary",
        sample_store(),
        candidate_hits=[],
    )
    assert result["query_entities"] == []
    assert result["paths"] == []
