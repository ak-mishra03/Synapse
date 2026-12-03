from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.graph.builder import build_knowledge_graph, graph_payload
from app.graph.multihop import search_multihop
from app.ingestion.chunker import chunk_pages
from app.ingestion.pdf_extractor import PDFExtractionError, extract_pdf
from app.models.schemas import (
    GraphEntity,
    GraphEvidence,
    GraphRelation,
    GraphRelationEvidence,
    HealthResponse,
    KnowledgeGraphResponse,
    MultiHopSearchRequest,
    MultiHopSearchResponse,
    HybridSearchHit,
    HybridSearchRequest,
    HybridSearchResponse,
    KeywordSearchHit,
    KeywordSearchRequest,
    KeywordSearchResponse,
    PaperDetailResponse,
    PaperResponse,
    PassageResponse,
    SemanticSearchHit,
    SemanticSearchRequest,
    SemanticSearchResponse,
    UploadResponse,
    BatchUploadItem,
    BatchUploadResponse,
)
from app.retrieval.bm25 import search_keyword
from app.retrieval.hybrid import search_hybrid
from app.retrieval.semantic import MODEL_NAME, search_semantic
from app.storage.memory import paper_store

router = APIRouter()
MAX_UPLOAD_BYTES = 20 * 1024 * 1024


def _paper_response(paper) -> PaperResponse:
    return PaperResponse(
        paper_id=paper.paper_id,
        title=paper.title,
        authors=paper.authors,
        filename=paper.filename,
        page_count=paper.page_count,
        passage_count=len(paper.passages),
    )


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health_check() -> HealthResponse:
    return HealthResponse(status="ok", service="synapse-api")


@router.post(
    "/papers/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["papers"],
)
async def upload_paper(file: UploadFile = File(...)) -> UploadResponse:
    filename = file.filename or "uploaded.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=415, detail="Only PDF files are supported.")

    data = await file.read(MAX_UPLOAD_BYTES + 1)
    await file.close()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="PDF exceeds the 20 MB upload limit.")

    try:
        extracted = extract_pdf(data, filename=filename)
    except PDFExtractionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    chunks = chunk_pages(extracted.pages)
    paper = paper_store.add_paper(filename, extracted, chunks)
    response = _paper_response(paper)
    return UploadResponse(**response.model_dump(), message="PDF processed successfully.")


@router.post(
    "/papers/upload-batch",
    response_model=BatchUploadResponse,
    tags=["papers"],
)
async def upload_papers(files: list[UploadFile] = File(...)) -> BatchUploadResponse:
    """Process multiple PDFs independently and report success or failure for each."""
    if not files:
        raise HTTPException(status_code=400, detail="Select at least one PDF.")
    if len(files) > 20:
        raise HTTPException(status_code=400, detail="A maximum of 20 PDFs can be uploaded at once.")

    results: list[BatchUploadItem] = []
    for uploaded_file in files:
        filename = uploaded_file.filename or "uploaded.pdf"
        try:
            if not filename.lower().endswith(".pdf"):
                results.append(BatchUploadItem(filename=filename, success=False, message="Only PDF files are supported."))
                continue
            data = await uploaded_file.read(MAX_UPLOAD_BYTES + 1)
            if len(data) > MAX_UPLOAD_BYTES:
                results.append(BatchUploadItem(filename=filename, success=False, message="PDF exceeds the 20 MB upload limit."))
                continue
            try:
                extracted = extract_pdf(data, filename=filename)
            except PDFExtractionError as exc:
                results.append(BatchUploadItem(filename=filename, success=False, message=str(exc)))
                continue
            chunks = chunk_pages(extracted.pages)
            paper = paper_store.add_paper(filename, extracted, chunks)
            results.append(BatchUploadItem(filename=filename, success=True, paper=_paper_response(paper), message="PDF processed successfully."))
        finally:
            await uploaded_file.close()

    success_count = sum(item.success for item in results)
    return BatchUploadResponse(
        processed_count=len(results),
        success_count=success_count,
        failure_count=len(results) - success_count,
        results=results,
    )


@router.get("/papers", response_model=list[PaperResponse], tags=["papers"])
def list_papers() -> list[PaperResponse]:
    return [_paper_response(paper) for paper in paper_store.list_papers()]


@router.get("/papers/{paper_id}", response_model=PaperDetailResponse, tags=["papers"])
def get_paper(paper_id: str) -> PaperDetailResponse:
    paper = paper_store.get_paper(paper_id)
    if paper is None:
        raise HTTPException(status_code=404, detail="Paper not found.")

    return PaperDetailResponse(
        **_paper_response(paper).model_dump(),
        passages=[
            PassageResponse(
                passage_id=passage.passage_id,
                paper_id=passage.paper_id,
                text=passage.text,
                page_number=passage.page_number,
                chunk_index=passage.chunk_index,
            )
            for passage in paper.passages
        ],
    )


@router.get("/papers/{paper_id}/passages", response_model=list[PassageResponse], tags=["passages"])
def list_passages(paper_id: str) -> list[PassageResponse]:
    paper = paper_store.get_paper(paper_id)
    if paper is None:
        raise HTTPException(status_code=404, detail="Paper not found.")

    return [
        PassageResponse(
            passage_id=passage.passage_id,
            paper_id=passage.paper_id,
            text=passage.text,
            page_number=passage.page_number,
            chunk_index=passage.chunk_index,
        )
        for passage in paper.passages
    ]


@router.post(
    "/search/keyword",
    response_model=KeywordSearchResponse,
    tags=["retrieval"],
)
def keyword_search(request: KeywordSearchRequest) -> KeywordSearchResponse:
    hits = search_keyword(request.query, paper_store, request.top_k)
    return KeywordSearchResponse(
        query=request.query,
        results=[
            KeywordSearchHit(
                passage_id=hit.passage_id,
                paper_id=hit.paper_id,
                paper_title=hit.paper_title,
                text=hit.text,
                page_number=hit.page_number,
                score=hit.score,
            )
            for hit in hits
        ],
    )


@router.post(
    "/search/semantic",
    response_model=SemanticSearchResponse,
    tags=["retrieval"],
)
def semantic_search(request: SemanticSearchRequest) -> SemanticSearchResponse:
    hits = search_semantic(request.query, paper_store, request.top_k)
    return SemanticSearchResponse(
        query=request.query,
        model_name=MODEL_NAME,
        results=[
            SemanticSearchHit(
                passage_id=hit.passage_id,
                paper_id=hit.paper_id,
                paper_title=hit.paper_title,
                text=hit.text,
                page_number=hit.page_number,
                score=hit.score,
            )
            for hit in hits
        ],
    )


@router.post(
    "/search/hybrid",
    response_model=HybridSearchResponse,
    tags=["retrieval"],
)
def hybrid_search(request: HybridSearchRequest) -> HybridSearchResponse:
    hits = search_hybrid(request.query, paper_store, request.top_k)
    return HybridSearchResponse(
        query=request.query,
        results=[
            HybridSearchHit(
                passage_id=hit.passage_id,
                paper_id=hit.paper_id,
                paper_title=hit.paper_title,
                text=hit.text,
                page_number=hit.page_number,
                score=hit.score,
                keyword_rank=hit.keyword_rank,
                semantic_rank=hit.semantic_rank,
                retrieval_sources=hit.retrieval_sources,
            )
            for hit in hits
        ],
    )



@router.get("/graph", response_model=KnowledgeGraphResponse, tags=["knowledge graph"])
def get_knowledge_graph() -> KnowledgeGraphResponse:
    """Build the current graph and return entities, co-occurrences, and evidence."""
    payload = graph_payload(build_knowledge_graph(paper_store))
    return KnowledgeGraphResponse(**payload)


@router.get("/graph/entities/{entity_id}", response_model=GraphEntity, tags=["knowledge graph"])
def get_graph_entity(entity_id: str) -> GraphEntity:
    payload = graph_payload(build_knowledge_graph(paper_store))
    for entity in payload["entities"]:
        if entity["entity_id"] == entity_id:
            return GraphEntity(**entity)
    raise HTTPException(status_code=404, detail="Entity not found in the current paper collection.")




@router.post(
    "/search/multihop",
    response_model=MultiHopSearchResponse,
    tags=["retrieval", "knowledge graph"],
)
def multi_hop_search(request: MultiHopSearchRequest) -> MultiHopSearchResponse:
    """Return evidence-backed paths seeded by query or hybrid-retrieved entities."""
    payload = search_multihop(
        request.query,
        paper_store,
        top_k=request.top_k,
        max_hops=request.max_hops,
    )
    return MultiHopSearchResponse(query=request.query, max_hops=request.max_hops, **payload)
