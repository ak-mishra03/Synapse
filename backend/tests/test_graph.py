from types import SimpleNamespace

from app.graph.builder import build_knowledge_graph, extract_entities, graph_payload


def test_extract_entities_is_case_insensitive_and_typed():
    entities = extract_entities(
        "We compare BERT with BM25 on the SQuAD dataset for information retrieval."
    )
    pairs = {(item["name"], item["category"]) for item in entities}
    assert ("BERT", "method") in pairs
    assert ("BM25", "method") in pairs
    assert ("SQuAD", "dataset") in pairs
    assert ("Information Retrieval", "concept") in pairs


def test_graph_edges_are_cooccurrence_and_keep_evidence():
    passage = SimpleNamespace(
        passage_id="passage-1", page_number=4,
        text="BERT was evaluated on the SQuAD dataset for information retrieval.",
    )
    paper = SimpleNamespace(paper_id="paper-1", title="Example paper", passages=[passage])
    store = SimpleNamespace(list_papers=lambda: [paper])

    payload = graph_payload(build_knowledge_graph(store))
    assert payload["entity_count"] == 3
    assert payload["relation_count"] == 3
    assert all(edge["relation"] == "CO_OCCURS_WITH" for edge in payload["relations"])
    assert all(edge["evidence"][0]["passage_id"] == "passage-1" for edge in payload["relations"])
    assert all(entity["evidence"][0]["page_number"] == 4 for entity in payload["entities"])


def test_empty_store_returns_empty_graph():
    payload = graph_payload(build_knowledge_graph(SimpleNamespace(list_papers=lambda: [])))
    assert payload["entity_count"] == 0
    assert payload["relation_count"] == 0
    assert payload["entities"] == []
