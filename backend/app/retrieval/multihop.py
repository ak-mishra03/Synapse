from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import networkx as nx

from app.graph.builder import build_knowledge_graph, extract_entities
from app.retrieval.hybrid import HybridHit, search_hybrid
from app.storage.memory import InMemoryPaperStore


@dataclass(frozen=True)
class MultiHopResult:
    seed_entities: list[dict[str, str]]
    seed_passages: list[HybridHit]
    direct_connections: list[dict[str, Any]]
    paths: list[dict[str, Any]]


def _node_payload(graph: nx.Graph, entity_id: str) -> dict[str, str]:
    data = graph.nodes[entity_id]
    return {
        "entity_id": entity_id,
        "name": data["name"],
        "category": data["category"],
    }


def _edge_payload(graph: nx.Graph, source: str, target: str) -> dict[str, Any]:
    data = graph[source][target]
    return {
        "source": _node_payload(graph, source),
        "target": _node_payload(graph, target),
        "relation": data["relation"],
        "cooccurrence_count": data["cooccurrence_count"],
        "evidence": data["evidence"],
    }


def _find_paths(
    graph: nx.Graph,
    seed_ids: list[str],
    max_hops: int,
    max_paths: int,
) -> list[dict[str, Any]]:
    candidates: dict[tuple[str, ...], dict[str, Any]] = {}
    expansion_budget = max(200, max_paths * 40)

    for seed_id in seed_ids:
        stack: list[tuple[str, list[str]]] = [(seed_id, [seed_id])]
        expansions = 0
        while stack and expansions < expansion_budget:
            current, path = stack.pop()
            if len(path) - 1 >= max_hops:
                continue
            neighbors = sorted(graph.neighbors(current), reverse=True)
            for neighbor in neighbors:
                if neighbor in path:
                    continue
                expansions += 1
                next_path = [*path, neighbor]
                if len(next_path) >= 3:
                    forward = tuple(next_path)
                    reverse = tuple(reversed(next_path))
                    canonical = min(forward, reverse)
                    if canonical not in candidates:
                        edges = [
                            _edge_payload(graph, next_path[i], next_path[i + 1])
                            for i in range(len(next_path) - 1)
                        ]
                        support_counts = [edge["cooccurrence_count"] for edge in edges]
                        candidates[canonical] = {
                            "seed_entity_id": seed_id,
                            "target_entity_id": next_path[-1],
                            "nodes": [_node_payload(graph, node_id) for node_id in next_path],
                            "edges": edges,
                            "hops": len(next_path) - 1,
                            "support_score": float(sum(support_counts)),
                            "minimum_edge_support": min(support_counts),
                        }
                if len(next_path) - 1 < max_hops:
                    stack.append((neighbor, next_path))
                if expansions >= expansion_budget:
                    break

    ranked = sorted(
        candidates.values(),
        key=lambda item: (
            -item["minimum_edge_support"],
            -item["support_score"],
            item["hops"],
            tuple(node["entity_id"] for node in item["nodes"]),
        ),
    )
    return ranked[:max_paths]


def search_multihop(
    query: str,
    store: InMemoryPaperStore,
    top_k: int = 5,
    max_hops: int = 3,
    max_paths: int = 10,
) -> MultiHopResult:
    """Retrieve hybrid seed passages and bounded paths through the co-occurrence graph."""
    if not query.strip():
        return MultiHopResult([], [], [], [])

    graph = build_knowledge_graph(store)
    seed_passages = search_hybrid(query, store, top_k=top_k)

    # Prefer entities explicitly named in the query. If none are recognized,
    # fall back to entities found in the highest-ranked retrieved passages.
    query_entities = extract_entities(query)
    seed_entities = [
        entity for entity in query_entities
        if graph.has_node(entity["entity_id"])
    ]
    if not seed_entities:
        found: dict[str, dict[str, str]] = {}
        for hit in seed_passages:
            for entity in extract_entities(hit.text):
                if graph.has_node(entity["entity_id"]):
                    found.setdefault(entity["entity_id"], entity)
        seed_entities = list(found.values())

    seed_entities.sort(key=lambda item: (item["category"], item["name"].casefold()))
    seed_ids = [entity["entity_id"] for entity in seed_entities]

    direct_connections = []
    for seed_id in seed_ids:
        for neighbor in sorted(graph.neighbors(seed_id)):
            direct_connections.append(_edge_payload(graph, seed_id, neighbor))
    direct_connections.sort(
        key=lambda item: (
            -item["cooccurrence_count"],
            item["source"]["entity_id"],
            item["target"]["entity_id"],
        )
    )

    paths = _find_paths(graph, seed_ids, max_hops=max_hops, max_paths=max_paths)
    return MultiHopResult(
        seed_entities=seed_entities,
        seed_passages=seed_passages,
        direct_connections=direct_connections,
        paths=paths,
    )
