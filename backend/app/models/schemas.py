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


class BatchUploadItem(BaseModel):
    filename: str
    success: bool
    paper: PaperResponse | None = None
    message: str


class BatchUploadResponse(BaseModel):
    processed_count: int = Field(ge=0)
    success_count: int = Field(ge=0)
    failure_count: int = Field(ge=0)
    results: list[BatchUploadItem]
