from __future__ import annotations

import re
from collections import Counter
from itertools import combinations
from typing import Any

import networkx as nx

from app.storage.memory import InMemoryPaperStore

# Transparent starter vocabulary, not a general-purpose scientific NER model.
ENTITY_LEXICON: dict[str, dict[str, str]] = {
    "method": {
        "BERT": "BERT", "Transformer": "Transformer", "CNN": "CNN",
        "RNN": "RNN", "LSTM": "LSTM", "Graph Neural Network": "Graph Neural Network",
        "GNN": "GNN", "BM25": "BM25", "TF-IDF": "TF-IDF",
        "Support Vector Machine": "Support Vector Machine", "Random Forest": "Random Forest",
        "Word2Vec": "Word2Vec", "Sentence-BERT": "Sentence-BERT", "FAISS": "FAISS",
    },
    "dataset": {
        "ImageNet": "ImageNet", "MNIST": "MNIST", "SQuAD": "SQuAD",
        "GLUE": "GLUE", "MDA-QA": "MDA-QA", "SPIQA": "SPIQA",
        "CoNLL-2003": "CoNLL-2003", "CIFAR-10": "CIFAR-10", "CIFAR-100": "CIFAR-100",
    },
    "concept": {
        "information retrieval": "Information Retrieval", "knowledge graph": "Knowledge Graph",
        "mobile learning": "Mobile Learning", "deep learning": "Deep Learning",
        "machine learning": "Machine Learning", "natural language processing": "Natural Language Processing",
        "semantic search": "Semantic Search", "multi-hop reasoning": "Multi-hop Reasoning",
        "graph neural networks": "Graph Neural Networks", "neural networks": "Neural Networks",
    },
}


def _entity_id(category: str, name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")
    return f"{category}:{slug}"


def extract_entities(text: str) -> list[dict[str, str]]:
    """Find lexicon-listed methods, datasets, and concepts in a passage."""
    found: dict[str, dict[str, str]] = {}
    for category, terms in ENTITY_LEXICON.items():
        for term, canonical_name in terms.items():
            pattern = re.compile(
                r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])",
                re.IGNORECASE,
            )
            if pattern.search(text):
                entity_id = _entity_id(category, canonical_name)
                found[entity_id] = {
                    "entity_id": entity_id, "name": canonical_name, "category": category,
                }
    return sorted(found.values(), key=lambda item: (item["category"], item["name"]))


def build_knowledge_graph(store: InMemoryPaperStore) -> nx.Graph:
    """Build a graph where edges mean two lexicon entities share a passage."""
    graph = nx.Graph()
    for paper in store.list_papers():
        for passage in paper.passages:
            entities = extract_entities(passage.text)
            for entity in entities:
                entity_id = entity["entity_id"]
                if not graph.has_node(entity_id):
                    graph.add_node(
                        entity_id, name=entity["name"], category=entity["category"],
                        mention_count=0, evidence=[],
                    )
                node = graph.nodes[entity_id]
                node["mention_count"] += 1
                node["evidence"].append({
                    "paper_id": paper.paper_id, "paper_title": paper.title,
                    "passage_id": passage.passage_id, "page_number": passage.page_number,
                    "excerpt": passage.text[:360],
                })
            for left, right in combinations(entities, 2):
                source, target = left["entity_id"], right["entity_id"]
                evidence = {
                    "paper_id": paper.paper_id, "passage_id": passage.passage_id,
                    "page_number": passage.page_number,
                }
                if graph.has_edge(source, target):
                    graph[source][target]["cooccurrence_count"] += 1
                    graph[source][target]["evidence"].append(evidence)
                else:
                    graph.add_edge(
                        source, target, relation="CO_OCCURS_WITH",
                        cooccurrence_count=1, evidence=[evidence],
                    )
    return graph


def graph_payload(graph: nx.Graph) -> dict[str, Any]:
    entities = [{
        "entity_id": entity_id, "name": data["name"], "category": data["category"],
        "mention_count": data["mention_count"], "evidence": data["evidence"],
    } for entity_id, data in graph.nodes(data=True)]
    entities.sort(key=lambda item: (-item["mention_count"], item["name"].casefold()))

    relations = [{
        "source": source, "target": target, "relation": data["relation"],
        "cooccurrence_count": data["cooccurrence_count"], "evidence": data["evidence"],
    } for source, target, data in graph.edges(data=True)]
    relations.sort(key=lambda item: (-item["cooccurrence_count"], item["source"], item["target"]))

    category_counts = Counter(item["category"] for item in entities)
    paper_ids = {
        evidence["paper_id"]
        for entity in entities for evidence in entity["evidence"]
    }
    return {
        "paper_count": len(paper_ids), "entity_count": len(entities),
        "relation_count": len(relations), "category_counts": dict(category_counts),
        "entities": entities, "relations": relations,
    }
