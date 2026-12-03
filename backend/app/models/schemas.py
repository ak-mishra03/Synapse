from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    service: str


class PassageResponse(BaseModel):
    passage_id: str
    paper_id: str
    text: str
    page_number: int = Field(ge=1)
    chunk_index: int = Field(ge=0)


class PaperResponse(BaseModel):
    paper_id: str
    title: str
    authors: str | None = None
    filename: str
    page_count: int = Field(ge=1)
    passage_count: int = Field(ge=0)


class PaperDetailResponse(PaperResponse):
    passages: list[PassageResponse]


class UploadResponse(PaperResponse):
    message: str


class KeywordSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)


class KeywordSearchHit(BaseModel):
    passage_id: str
    paper_id: str
    paper_title: str
    text: str
    page_number: int = Field(ge=1)
    score: float


class KeywordSearchResponse(BaseModel):
    query: str
    retrieval_method: str = "BM25"
    results: list[KeywordSearchHit]


class SemanticSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)


class SemanticSearchHit(BaseModel):
    passage_id: str
    paper_id: str
    paper_title: str
    text: str
    page_number: int = Field(ge=1)
    score: float


class SemanticSearchResponse(BaseModel):
    query: str
    retrieval_method: str = "semantic"
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    results: list[SemanticSearchHit]


class HybridSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)


class HybridSearchHit(BaseModel):
    passage_id: str
    paper_id: str
    paper_title: str
    text: str
    page_number: int = Field(ge=1)
    score: float
    keyword_rank: int | None = None
    semantic_rank: int | None = None
    retrieval_sources: list[str]


class HybridSearchResponse(BaseModel):
    query: str
    retrieval_method: str = "hybrid_rrf"
    fusion_method: str = "Reciprocal Rank Fusion"
    results: list[HybridSearchHit]


class GraphEvidence(BaseModel):
    paper_id: str
    paper_title: str | None = None
    passage_id: str
    page_number: int = Field(ge=1)
    excerpt: str | None = None


class GraphEntity(BaseModel):
    entity_id: str
    name: str
    category: str
    mention_count: int = Field(ge=1)
    evidence: list[GraphEvidence]


class GraphRelationEvidence(BaseModel):
    paper_id: str
    passage_id: str
    page_number: int = Field(ge=1)


class GraphRelation(BaseModel):
    source: str
    target: str
    relation: str = "CO_OCCURS_WITH"
    cooccurrence_count: int = Field(ge=1)
    evidence: list[GraphRelationEvidence]


class KnowledgeGraphResponse(BaseModel):
    paper_count: int
    entity_count: int
    relation_count: int
    category_counts: dict[str, int]
    entities: list[GraphEntity]
    relations: list[GraphRelation]


class MultiHopSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)
    max_hops: int = Field(default=3, ge=1, le=4)
    max_paths: int = Field(default=10, ge=1, le=30)


class MultiHopNode(BaseModel):
    entity_id: str
    name: str
    category: str


class MultiHopEdgeEvidence(BaseModel):
    paper_id: str
    passage_id: str
    page_number: int = Field(ge=1)


class MultiHopConnection(BaseModel):
    source: MultiHopNode
    target: MultiHopNode
    relation: str = "CO_OCCURS_WITH"
    cooccurrence_count: int = Field(ge=1)
    evidence: list[MultiHopEdgeEvidence]


class MultiHopPath(BaseModel):
    seed_entity_id: str
    target_entity_id: str
    nodes: list[MultiHopNode]
    edges: list[MultiHopConnection]
    hops: int = Field(ge=2)
    support_score: float
    minimum_edge_support: int = Field(ge=1)


class MultiHopSearchResponse(BaseModel):
    query: str
    retrieval_method: str = "hybrid_rrf_plus_graph_traversal"
    max_hops: int
    seed_entities: list[MultiHopNode]
    seed_passages: list[HybridSearchHit]
    direct_connections: list[MultiHopConnection]
    paths: list[MultiHopPath]
    relation_note: str = (
        "CO_OCCURS_WITH means the entities appeared in the same passage; "
        "it does not establish a semantic, causal, or method-dataset relationship."
    )


class MultiHopSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=10)
    max_hops: int = Field(default=2, ge=1, le=3)


class MultiHopPathNode(BaseModel):
    entity_id: str
    name: str
    category: str
    mention_count: int
    evidence: list[GraphEvidence]


class MultiHopPathEdge(BaseModel):
    source: str
    target: str
    relation: str
    cooccurrence_count: int
    evidence: list[GraphRelationEvidence]


class MultiHopPath(BaseModel):
    nodes: list[MultiHopPathNode]
    edges: list[MultiHopPathEdge]
    hop_count: int
    score: float
    seed_entity_id: str
    seed_source: str
    seed_retrieval_rank: int | None = None
    seed_passage_ids: list[str]
    edge_support_count: int


class MultiHopSearchResponse(BaseModel):
    query: str
    retrieval_method: str = "hybrid_seeded_graph_paths"
    query_entities: list[dict[str, str]]
    paths: list[MultiHopPath]
    note: str
