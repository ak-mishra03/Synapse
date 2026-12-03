# Synapse — Agent Handoff

Last updated: 2026-12-03

## Project goal
Build a research prototype for graph-enhanced, multi-hop scientific information retrieval. Keep retrieval deterministic and evidence-grounded; do not make the core pipeline depend on an LLM or custom model training.

## Current branch and PR
- Working branch: milestone/backend-foundation-v2
- Existing PR: #2 — https://github.com/ak-mishra03/Synapse/pull/2
- PR #2 is open and not merged. Do not merge it without the user's explicit instruction.

## Completed implementation
- FastAPI backend scaffold and health endpoint.
- PDF upload, text extraction with PyMuPDF, page-aware chunking, in-memory paper/passage storage.
- BM25 keyword retrieval: POST /search/keyword.
- Semantic retrieval using sentence-transformers/all-MiniLM-L6-v2 + FAISS: POST /search/semantic.
- Hybrid retrieval using Reciprocal Rank Fusion (RRF): POST /search/hybrid.
- Retrieval responses preserve paper, passage, and page references.
- Tests exist for ingestion, chunking, keyword, semantic, and hybrid retrieval. Run locally; do not assume tests pass after new changes without running them.

## Current backend limitations
- In-memory paper store and FAISS index are cleared when the API process restarts.
- PDF title falls back to "Untitled research paper" when metadata has no title; filename is retained separately.
- Scanned PDFs/OCR are not supported.
- Semantic model weights download on first real semantic request.
- Retrieval returns evidence passages; it does not synthesize a natural-language answer.

## Current milestone work
- Implemented a transparent lexicon-based entity extraction baseline for methods, datasets, and concepts.
- Implemented a NetworkX co-occurrence graph with passage-level evidence.
- GET /graph and GET /graph/entities/{entity_id} expose graph data.
- CO_OCCURS_WITH means same-passage co-occurrence only; it is not a causal, semantic, or uses/evaluated-on relation.
- A minimal React frontend is now being added after this backend slice.

## Frontend direction
- Simple Vite + React + TypeScript or JavaScript.
- One page: upload PDF, enter query, select Hybrid/Keyword/Semantic, show ranked passages and paper/page references.
- Plain light background, restrained typography, neutral borders, simple buttons. Avoid gradients, oversized hero sections, glowing cards, excessive rounded pills, animated blobs, and generic AI marketing copy.
- Backend base URL configurable via VITE_API_BASE_URL, default local API at http://127.0.0.1:8000.
- Do not add authentication, state management libraries, charts, or a complex graph visualization in this prototype.

## Next tasks
1. Run backend tests locally; fix any failures.
2. Install frontend dependencies and verify upload/search/graph against FastAPI.
3. Add a short manual demo script and sample queries.
4. Improve PDF metadata extraction so papers do not default to Untitled research paper.
5. Design evidence-grounded multi-hop path retrieval; retain passage references on every hop.

## Commands
From repository root:
```bash
cd backend
uv sync
uv run pytest
uv run uvicorn app.main:app --reload
```

Frontend (once scaffolded):
```bash
cd frontend
npm install
npm run dev
```

## Guardrails
- Project name is Synapse.
- No frontend polish before backend demo slice is complete.
- No Neo4j, Elasticsearch, Redis, queues, microservices, custom-trained models, LLM dependency, or arbitrary crawler in V1.
- Do not claim a feature is complete until implemented and tested.
- Keep source passage IDs, paper IDs, and page numbers attached to evidence.
