from __future__ import annotations

from math import log1p
from typing import Any

import networkx as nx

from app.graph.builder import build_knowledge_graph, extract_entities
from app.retrieval.hybrid import search_hybrid
from app.storage.memory import InMemoryPaperStore


PATH_NOTE = (
    "Each edge means the two entities co-occurred in the cited passage. "
    "A path is a chain of co-occurrences, not proof of a direct semantic, "
    "causal, or method-to-dataset relationship."
)


def search_multihop(
    query: str,
    store: InMemoryPaperStore,
    top_k: int = 5,
    max_hops: int = 2,
    candidate_hits: list | None = None,
) -> dict[str, Any]:
    """Find short, evidence-backed paths starting from query or retrieved entities.

    If the query contains lexicon entities, those become path seeds. Otherwise,
    entities found in the top hybrid-retrieved passages become seeds. All graph
    edges retain their original passage references and CO_OCCURS_WITH label.
    """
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
    direct_entities = extract_entities(query)
    for entity in direct_entities:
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
                current = seed_info.setdefault(
                    entity_id,
                    {"source": "retrieved_passage", "retrieval_rank": rank, "passage_ids": []},
                )
                current["retrieval_rank"] = min(current["retrieval_rank"], rank)
                if hit.passage_id not in current["passage_ids"]:
                    current["passage_ids"].append(hit.passage_id)

    if not seed_info:
        return {"query_entities": [], "paths": [], "note": PATH_NOTE}

    paths_by_key: dict[tuple[str, ...], dict[str, Any]] = {}
    max_candidates = max(top_k * 30, 100)

    for seed_id in sorted(seed_info):
        targets = sorted(node_id for node_id in graph.nodes if node_id != seed_id)
        for target_id in targets:
            for node_path in nx.all_simple_paths(
                graph, source=seed_id, target=target_id, cutoff=max_hops
            ):
                if len(node_path) < 2:
                    continue
                reverse = tuple(reversed(node_path))
                key = min(tuple(node_path), reverse)
                if key in paths_by_key:
                    continue

                edges = []
                edge_support = 0
                for source, target in zip(node_path, node_path[1:]):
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
                retrieval_rank = seed["retrieval_rank"]
                score = (1.0 / (retrieval_rank + 1)) + (
                    0.01 * sum(log1p(edge["cooccurrence_count"]) for edge in edges)
                )
                nodes = []
                for entity_id in node_path:
                    node = graph.nodes[entity_id]
                    nodes.append({
                        "entity_id": entity_id,
                        "name": node["name"],
                        "category": node["category"],
                        "mention_count": node["mention_count"],
                        "evidence": node["evidence"][:5],
                    })

                paths_by_key[key] = {
                    "nodes": nodes,
                    "edges": edges,
                    "hop_count": len(edges),
                    "score": score,
                    "seed_entity_id": seed_id,
                    "seed_source": seed["source"],
                    "seed_retrieval_rank": retrieval_rank or None,
                    "seed_passage_ids": seed["passage_ids"],
                    "edge_support_count": edge_support,
                }
                if len(paths_by_key) >= max_candidates:
                    break
            if len(paths_by_key) >= max_candidates:
                break
        if len(paths_by_key) >= max_candidates:
            break

    ranked_paths = sorted(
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
        "paths": ranked_paths[:top_k],
        "note": PATH_NOTE,
    }
