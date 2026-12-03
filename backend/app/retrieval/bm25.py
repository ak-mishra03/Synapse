import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from app.storage.memory import InMemoryPaperStore


@dataclass(frozen=True)
class KeywordHit:
    passage_id: str
    paper_id: str
    paper_title: str
    text: str
    page_number: int
    score: float


def tokenize(text: str) -> list[str]:
    """Normalize scientific text into simple lowercase alphanumeric tokens."""
    return re.findall(r"[a-z0-9]+", text.lower())


def search_keyword(
    query: str,
    store: InMemoryPaperStore,
    top_k: int = 5,
) -> list[KeywordHit]:
    """Run BM25 over the passages currently held in the paper store."""
    query_tokens = tokenize(query)
    if not query_tokens or top_k < 1:
        return []

    documents = [
        (paper, passage)
        for paper in store.list_papers()
        for passage in paper.passages
    ]
    if not documents:
        return []

    tokenized_corpus = [tokenize(passage.text) for _, passage in documents]
    if not any(tokenized_corpus):
        return []

    index = BM25Okapi(tokenized_corpus)
    scores = index.get_scores(query_tokens)

    ranked = sorted(
        zip(documents, scores),
        key=lambda item: float(item[1]),
        reverse=True,
    )

    hits: list[KeywordHit] = []
    for (paper, passage), score in ranked:
        numeric_score = float(score)
        if numeric_score <= 0:
            continue
        hits.append(
            KeywordHit(
                passage_id=passage.passage_id,
                paper_id=paper.paper_id,
                paper_title=paper.title,
                text=passage.text,
                page_number=passage.page_number,
                score=numeric_score,
            )
        )
        if len(hits) == top_k:
            break

    return hits
