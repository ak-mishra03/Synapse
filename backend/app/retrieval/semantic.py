from dataclasses import dataclass

import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

from app.storage.memory import InMemoryPaperStore


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@dataclass(frozen=True)
class SemanticHit:
    passage_id: str
    paper_id: str
    paper_title: str
    text: str
    page_number: int
    score: float


class SemanticSearchEngine:
    """In-memory cosine-similarity index over stored passages.

    The transformer is loaded lazily on the first semantic-search request.
    The index is rebuilt when the set or order of passage IDs changes.
    """

    def __init__(self, model_name: str = MODEL_NAME, model=None) -> None:
        self.model_name = model_name
        self._model = model
        self._indexed_ids: tuple[str, ...] = ()
        self._index = None
        self._passage_refs: list[tuple[object, object]] = []

    def _get_model(self):
        if self._model is None:
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def _rebuild_index(self, store: InMemoryPaperStore) -> None:
        documents = [
            (paper, passage)
            for paper in store.list_papers()
            for passage in paper.passages
            if passage.text.strip()
        ]
        passage_ids = tuple(passage.passage_id for _, passage in documents)

        if passage_ids == self._indexed_ids and (self._index is not None or not documents):
            return

        if not documents:
            self._indexed_ids = ()
            self._passage_refs = []
            self._index = None
            return

        texts = [passage.text for _, passage in documents]
        vectors = self._get_model().encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        vectors = np.asarray(vectors, dtype="float32")
        if vectors.ndim != 2 or vectors.shape[0] != len(documents):
            raise ValueError("Embedding model returned an invalid vector matrix.")

        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)
        self._indexed_ids = passage_ids
        self._passage_refs = documents
        self._index = index

    def search(
        self,
        query: str,
        store: InMemoryPaperStore,
        top_k: int = 5,
    ) -> list[SemanticHit]:
        if not query.strip() or top_k < 1:
            return []

        self._rebuild_index(store)
        if self._index is None:
            return []

        query_vector = self._get_model().encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        query_vector = np.asarray(query_vector, dtype="float32")
        if query_vector.ndim != 2 or query_vector.shape[0] != 1:
            raise ValueError("Embedding model returned an invalid query vector.")
        if query_vector.shape[1] != self._index.d:
            raise ValueError("Query embedding dimension does not match the passage index.")

        limit = min(top_k, len(self._passage_refs))
        scores, indices = self._index.search(query_vector, limit)

        hits: list[SemanticHit] = []
        for score, index_position in zip(scores[0], indices[0]):
            if index_position < 0:
                continue
            paper, passage = self._passage_refs[int(index_position)]
            hits.append(
                SemanticHit(
                    passage_id=passage.passage_id,
                    paper_id=paper.paper_id,
                    paper_title=paper.title,
                    text=passage.text,
                    page_number=passage.page_number,
                    score=float(score),
                )
            )
        return hits


semantic_search_engine = SemanticSearchEngine()


def search_semantic(
    query: str,
    store: InMemoryPaperStore,
    top_k: int = 5,
) -> list[SemanticHit]:
    return semantic_search_engine.search(query, store, top_k)
