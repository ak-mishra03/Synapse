# Synapse

Graph-enhanced multi-hop scientific information retrieval.

Synapse is a research prototype for finding relevant passages across scientific papers and exposing relationships between research concepts. The initial milestone focuses on a reliable backend pipeline with a small local prototype frontend.

## Current milestone

- [x] Repository and backend scaffold
- [x] PDF text extraction and passage chunking
- [x] Paper and passage metadata storage
- [x] BM25 keyword retrieval
- [x] Semantic retrieval (Sentence Transformers + FAISS)
- [x] Hybrid retrieval (BM25 + semantic using Reciprocal Rank Fusion)
- [x] Baseline lexicon entity extraction and evidence-linked co-occurrence graph (28-test suite passed)
- [ ] Multi-hop graph traversal baseline (implementation and API tests added; latest test run pending)

Only mark a capability complete when it is implemented and tested.

## Backend setup

Requires Python 3.12.

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload
```

Run the backend tests with `uv run pytest`. The first semantic-search request downloads the pretrained `sentence-transformers/all-MiniLM-L6-v2` model if it is not already cached.

On Windows, run the same commands from PowerShell; `uv` manages the virtual environment automatically.

Open `http://127.0.0.1:8000/docs` for the API documentation and `http://127.0.0.1:8000/health` for the health check. Available retrieval endpoints are `POST /search/keyword` (BM25), `POST /search/semantic` (embedding similarity), and `POST /search/hybrid` (BM25 + semantic fused with Reciprocal Rank Fusion). Hybrid results include the fused rank score, each retriever's rank when present, retrieval sources, and passage/paper/page references. GET /graph builds an evidence-linked graph from the current in-memory papers; GET /graph/entities/{entity_id} returns one entity and its source passages. POST /search/multihop uses hybrid retrieval to find seed passages, then traverses bounded paths through the co-occurrence graph. It returns seed passages, direct connections, multi-hop paths, and passage/page evidence for each edge. Graph edges are labelled CO_OCCURS_WITH and mean only that two lexicon entities appeared in the same passage.

## Project structure

```text
backend/
  app/
    api/          # HTTP routes
    core/         # application configuration
    ingestion/    # PDF extraction and passage chunking
    models/       # API schemas and domain models
    retrieval/    # keyword, semantic, and hybrid retrieval
    graph/        # lexicon extraction and NetworkX graph construction
    storage/      # local prototype storage
  tests/
```

## Ingestion and retrieval quality

When PDF title metadata is missing or generic, Synapse uses the uploaded filename as a readable title fallback. The chunker also stops indexing content after a standalone References, Bibliography, Works Cited, or Literature Cited heading. This is a lightweight heuristic and should be checked against papers with unusual section layouts.

## Multi-hop retrieval baseline

Example request:

```json
{
  "query": "BERT",
  "top_k": 5,
  "max_hops": 3,
  "max_paths": 10
}
```

The query's known entities are preferred as graph seeds. If none are recognized, entities are extracted from the top hybrid-retrieved passages. Direct one-edge connections and paths of two or more edges are returned separately. Path ranking currently uses graph edge co-occurrence support; it is a traversal baseline, not a relevance-trained path ranker. Every edge includes paper, passage, and page evidence. A chain of co-occurrences must not be interpreted as proof of a direct semantic, causal, or method-to-dataset relationship.

## Multi-hop evidence retrieval

POST /search/multihop accepts a query, top_k, and max_hops (1–3). It prefers entities explicitly present in the query; if none match the current graph vocabulary, it uses entities found in hybrid-retrieved passages. Returned paths include entity nodes, co-occurrence edges, and source passage/page references. Paths are chains of co-occurrences, not verified semantic, causal, or method-to-dataset relationships. The prototype frontend includes a Multi-hop evidence search option.

## Graph baseline

Entity extraction currently uses a small, editable vocabulary of methods, datasets, and concepts. It is a transparent baseline, not general scientific named-entity recognition. Graph edges represent same-passage co-occurrence only; they do not establish that a method uses a dataset or that one concept causes another. The graph is rebuilt from the current in-memory collection when requested.

## Frontend prototype

A minimal React interface is in frontend/. It supports PDF upload, keyword/semantic/hybrid search, and viewing graph entities and evidence. Run the API and frontend separately:

Backend terminal:

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload
```

Frontend terminal from the repository root:

```bash
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173. Set VITE_API_BASE_URL in frontend/.env.local if the API is hosted somewhere other than http://127.0.0.1:8000.

## Scope and limitations

The first milestone is a local research prototype, not a production deployment. Uploaded papers and the FAISS index currently live only in the API process memory and are cleared when the server restarts. The pretrained model is cached by Sentence Transformers on the machine after its first download. Do not commit research PDFs, generated indexes, model weights, credentials, or `.env` files to Git.
