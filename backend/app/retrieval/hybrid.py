from dataclasses import dataclass

from app.retrieval.bm25 import search_keyword
from app.retrieval.semantic import search_semantic
from app.storage.memory import InMemoryPaperStore


@dataclass(frozen=True)
class HybridHit:
    passage_id: str
    paper_id: str
    paper_title: str
    text: str
    page_number: int
    score: float
    keyword_rank: int | None
    semantic_rank: int | None
    retrieval_sources: list[str]


def reciprocal_rank_fusion(
    keyword_hits: list,
    semantic_hits: list,
    top_k: int = 5,
    rank_constant: int = 60,
) -> list[HybridHit]:
    """Merge ranked result lists using Reciprocal Rank Fusion (RRF).

    RRF uses ranks rather than raw BM25/cosine scores, so the two score
    scales do not need to be calibrated against each other.
    """
    if top_k < 1:
        return []
    if rank_constant < 1:
        raise ValueError("rank_constant must be at least 1.")

    fused: dict[str, dict] = {}

    for source, hits in (("keyword", keyword_hits), ("semantic", semantic_hits)):
        for rank, hit in enumerate(hits, start=1):
            item = fused.setdefault(
                hit.passage_id,
                {
                    "hit": hit,
                    "score": 0.0,
                    "keyword_rank": None,
                    "semantic_rank": None,
                    "retrieval_sources": [],
                },
            )
            item["score"] += 1.0 / (rank_constant + rank)
            item[f"{source}_rank"] = rank
            item["retrieval_sources"].append(source)

    ranked = sorted(
        fused.values(),
        key=lambda item: (-item["score"], item["hit"].passage_id),
    )

    return [
        HybridHit(
            passage_id=item["hit"].passage_id,
            paper_id=item["hit"].paper_id,
            paper_title=item["hit"].paper_title,
            text=item["hit"].text,
            page_number=item["hit"].page_number,
            score=item["score"],
            keyword_rank=item["keyword_rank"],
            semantic_rank=item["semantic_rank"],
            retrieval_sources=item["retrieval_sources"],
        )
        for item in ranked[:top_k]
    ]


def search_hybrid(
    query: str,
    store: InMemoryPaperStore,
    top_k: int = 5,
    rank_constant: int = 60,
) -> list[HybridHit]:
    """Retrieve candidates with BM25 and embeddings, then fuse their ranks."""
    if not query.strip() or top_k < 1:
        return []

    # Retrieve a wider candidate pool before returning the final top_k.
    candidate_k = min(max(top_k * 3, top_k), 60)
    keyword_hits = search_keyword(query, store, candidate_k)
    semantic_hits = search_semantic(query, store, candidate_k)

    return reciprocal_rank_fusion(
        keyword_hits,
        semantic_hits,
        top_k=top_k,
        rank_constant=rank_constant,
    )
