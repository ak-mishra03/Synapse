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
- PDF title falls back to a cleaned upload filename when metadata is missing or generic; verify this with varied PDFs.
- Scanned PDFs/OCR are not supported.
- Semantic model weights download on first real semantic request.
- Retrieval returns evidence passages and graph paths; it does not synthesize a natural-language answer.

## Current milestone work
- Implemented a transparent lexicon-based entity extraction baseline for methods, datasets, and concepts.
- Implemented a NetworkX co-occurrence graph with passage-level evidence.
- GET /graph and GET /graph/entities/{entity_id} expose graph data.
- CO_OCCURS_WITH means same-passage co-occurrence only; it is not a causal, semantic, or uses/evaluated-on relation.
- A minimal React + Vite frontend now exists in frontend/. It supports PDF upload, three retrieval modes, and graph entity summaries.

## Frontend direction
- Simple Vite + React + TypeScript or JavaScript.
- One page: upload PDF, enter query, select Hybrid/Keyword/Semantic, show ranked passages and paper/page references.
- Plain light background, restrained typography, neutral borders, simple buttons. Avoid gradients, oversized hero sections, glowing cards, excessive rounded pills, animated blobs, and generic AI marketing copy.
- Backend base URL configurable via VITE_API_BASE_URL, default local API at http://127.0.0.1:8000.
- Do not add authentication, state management libraries, charts, or a complex graph visualization in this prototype.

## Next tasks
1. Run backend tests locally; fix any failures.
2. Run frontend npm install and npm run build; fix any build issues.
3. Manually verify upload/search/graph end-to-end with FastAPI.
4. Improve PDF metadata extraction so papers do not default to Untitled research paper.
5. Run the latest full backend suite (including new multi-hop API tests) and fix any failures.
6. Validate multi-hop paths against a small real paper collection; inspect whether each hop's co-occurrence evidence is useful.
7. Validate bibliography-heading detection on papers with unusual section layouts; current rule stops indexing after a standalone References/Bibliography/Works Cited heading.

## Commands
From repository root:
```bash
cd backend
uv sync
uv run pytest
uv run uvicorn app.main:app --reload
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

## Multi-hop retrieval baseline (implementation added; local verification pending)
- POST /search/multihop first runs hybrid retrieval for seed passages, then traverses the NetworkX co-occurrence graph.
- Known entities named in the query are preferred as seeds; otherwise entities from retrieved passages are used.
- Returns seed passages, direct one-edge connections, and bounded simple paths with evidence on every edge.
- Path ranking currently uses edge co-occurrence counts (minimum and sum support), not a learned relevance score.
- API limits: top_k up to 20, max_hops up to 4, max_paths up to 30.
- Important: CO_OCCURS_WITH edges and paths do not establish semantic, causal, or method-to-dataset relationships.
- The frontend already has a Multi-hop evidence search option and renders paths with page evidence.

## Retrieval quality pass (in progress)
- PDF extraction now accepts the uploaded filename and uses it as a title fallback when metadata is missing or generic.
- Chunking now stops after a standalone References, Bibliography, Works Cited, or Literature Cited heading to avoid indexing bibliography pages.
- Tests have been added for both changes, but the updated suite has not yet been run locally.
- The bibliography rule is heuristic: verify it on varied PDFs before treating it as universally reliable.

## Multi-hop retrieval (implementation added; verification pending)
- POST /search/multihop uses hybrid retrieval to find seed passages when query terms do not match the graph vocabulary.
- Explicit query entities are preferred as seeds; otherwise entities from top retrieved passages are used.
- Bounded simple paths are ranked and returned with node and edge evidence references.
- Edges remain CO_OCCURS_WITH. A path is a chain of co-occurrences, not proof of a semantic or causal relationship.
- Frontend retrieval selector includes Multi-hop evidence and displays entity paths and cited page numbers.
- New tests cover two-hop evidence paths, passage-based seed fallback, empty matches, and the API response; local execution is still pending.

## Current frontend implementation
- frontend/ is a Vite + React JavaScript app with a restrained single-page layout.
- Upload PDFs, choose keyword/semantic/hybrid search, inspect passage/page references, and view entity counts/list.
- API base URL can be set with VITE_API_BASE_URL; default is http://127.0.0.1:8000.
- Vite runs at http://127.0.0.1:5173; FastAPI CORS allows localhost and 127.0.0.1 on port 5173.
- User confirmed the frontend production build completed; browser integration should still be manually checked.

## Guardrails
- Project name is Synapse.
- Keep the frontend at prototype quality until backend evidence retrieval and multi-hop behavior are validated.
- No Neo4j, Elasticsearch, Redis, queues, microservices, custom-trained models, LLM dependency, or arbitrary crawler in V1.
- Do not claim a feature is complete until implemented and tested.
- Keep source passage IDs, paper IDs, and page numbers attached to evidence.
