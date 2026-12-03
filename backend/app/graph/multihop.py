from __future__ import annotations

from math import log1p
from typing import Any

import networkx as nx

from app.graph.builder import build_knowledge_graph, extract_entities
from app.retrieval.hybrid import search_hybrid
from app.storage.memory import InMemoryPaperStore


PATH_NOTE = (
    "Each CO_OCCURS_WITH edge means its two entities appeared in the same cited passage. "
    "A path is a chain of co-occurrences, not proof of a direct semantic, causal, "
    "or method-to-dataset relationship."
)


def search_multihop(
    query: str,
    store: InMemoryPaperStore,
    top_k: int = 5,
    max_hops: int = 2,
    candidate_hits: list | None = None,
) -> dict[str, Any]:
    """Return bounded evidence-backed paths through the current co-occurrence graph."""
    if not query.strip() or top_k < 1:
        return {"query_entities": [], "paths": [], "note": PATH_NOTE}
    if max_hops < 1 or max_hops > 3:
        raise ValueError("max_hops must be between 1 and 3.")

    hits = candidate_hits
    if hits is None:
        hits = search_hybrid(query, store, top_k=min(max(top_k * 4, 12), 60))

    graph = build_knowledge_graph(store)
    if graph.number_of_nodes() == 0:
        return {"query_entities": [], "paths": [], "note": PATH_NOTE}

    seed_info: dict[str, dict[str, Any]] = {}
    for entity in extract_entities(query):
        entity_id = entity["entity_id"]
        if graph.has_node(entity_id):
            seed_info[entity_id] = {
                "source": "query",
                "retrieval_rank": 0,
                "passage_ids": [],
            }

    if not seed_info:
        for rank, hit in enumerate(hits, start=1):
            for entity in extract_entities(hit.text):
                entity_id = entity["entity_id"]
                if not graph.has_node(entity_id):
                    continue
                info = seed_info.setdefault(
                    entity_id,
                    {"source": "retrieved_passage", "retrieval_rank": rank, "passage_ids": []},
                )
                info["retrieval_rank"] = min(info["retrieval_rank"], rank)
                passage_id = getattr(hit, "passage_id", None)
                if passage_id and passage_id not in info["passage_ids"]:
                    info["passage_ids"].append(passage_id)

    if not seed_info:
        return {"query_entities": [], "paths": [], "note": PATH_NOTE}

    paths_by_key: dict[tuple[str, ...], dict[str, Any]] = {}
    # Bound path enumeration to avoid exponential work on dense graphs.
    expansion_budget = max(200, top_k * 40)
    expansions = 0

    for seed_id in sorted(seed_info):
        stack: list[tuple[str, list[str]]] = [(seed_id, [seed_id])]
        while stack and expansions < expansion_budget:
            current, node_path = stack.pop()
            if len(node_path) - 1 >= max_hops:
                continue
            for neighbor in sorted(graph.neighbors(current), reverse=True):
                if neighbor in node_path:
                    continue
                expansions += 1
                next_path = [*node_path, neighbor]
                canonical = min(tuple(next_path), tuple(reversed(next_path)))
                if canonical not in paths_by_key:
                    edges = []
                    edge_support = 0
                    for source, target in zip(next_path, next_path[1:]):
                        edge_data = graph[source][target]
                        edge_support += edge_data["cooccurrence_count"]
                        edges.append({
                            "source": source,
                            "target": target,
                            "relation": edge_data["relation"],
                            "cooccurrence_count": edge_data["cooccurrence_count"],
                            "evidence": edge_data["evidence"][:5],
                        })

                    seed = seed_info[seed_id]
                    rank = seed["retrieval_rank"]
                    score = (1.0 / (rank + 1)) + (
                        0.01 * sum(log1p(edge["cooccurrence_count"]) for edge in edges)
                    )
                    nodes = []
                    for entity_id in next_path:
                        data = graph.nodes[entity_id]
                        nodes.append({
                            "entity_id": entity_id,
                            "name": data["name"],
                            "category": data["category"],
                            "mention_count": data["mention_count"],
                            "evidence": data["evidence"][:5],
                        })
                    paths_by_key[canonical] = {
                        "nodes": nodes,
                        "edges": edges,
                        "hop_count": len(edges),
                        "score": score,
                        "seed_entity_id": seed_id,
                        "seed_source": seed["source"],
                        "seed_retrieval_rank": rank or None,
                        "seed_passage_ids": seed["passage_ids"],
                        "edge_support_count": edge_support,
                    }
                if len(next_path) - 1 < max_hops:
                    stack.append((neighbor, next_path))
                if expansions >= expansion_budget:
                    break
            if expansions >= expansion_budget:
                break
        if expansions >= expansion_budget:
            break

    ranked = sorted(
        paths_by_key.values(),
        key=lambda item: (
            -item["score"],
            item["hop_count"],
            -item["edge_support_count"],
            tuple(node["entity_id"] for node in item["nodes"]),
        ),
    )
    return {
        "query_entities": [
            {
                "entity_id": entity_id,
                "name": graph.nodes[entity_id]["name"],
                "category": graph.nodes[entity_id]["category"],
                "source": info["source"],
            }
            for entity_id, info in sorted(seed_info.items())
        ],
        "paths": ranked[:top_k],
        "note": PATH_NOTE,
    }
