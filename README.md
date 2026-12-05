# Synapse — Ingestion and Retrieval

A backend-focused scientific paper search prototype. This presentation branch contains only PDF ingestion, passage preparation, in-memory paper storage, and keyword, semantic, and hybrid retrieval.

## Included capabilities

- PDF text and metadata extraction with PyMuPDF
- Passage chunking with page references
- Single-PDF and batch-PDF upload
- In-memory paper and passage storage
- BM25 keyword retrieval
- Semantic retrieval with Sentence Transformers and FAISS
- Hybrid retrieval using Reciprocal Rank Fusion (RRF)
- Evidence results with paper, passage, and page references

## Backend setup

Requires Python 3.12 and `uv`.

```bash
cd backend
uv lock
uv sync
uv run uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for interactive API documentation.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | API health |
| POST | `/papers/upload` | Upload one PDF |
| POST | `/papers/upload-batch` | Upload multiple PDFs |
| GET | `/papers` | List uploaded papers |
| GET | `/papers/{paper_id}` | Get paper and passages |
| GET | `/papers/{paper_id}/passages` | List passages |
| POST | `/search/keyword` | BM25 keyword search |
| POST | `/search/semantic` | Embedding-based semantic search |
| POST | `/search/hybrid` | BM25 + semantic search with RRF |

The first semantic-search request downloads the pretrained `sentence-transformers/all-MiniLM-L6-v2` model if it is not already cached.

## Project structure

```text
backend/
  app/
    api/          # ingestion and retrieval HTTP routes
    ingestion/    # PDF extraction and passage chunking
    models/       # API schemas
    retrieval/    # BM25, semantic, and hybrid retrieval
    storage/      # in-memory paper and passage storage
  tests/
```

## Limitations

- Uploaded papers and the semantic index are held in process memory and are cleared when the API restarts.
- Entity extraction, knowledge graphs, multi-hop retrieval, and the React frontend are intentionally excluded from this presentation branch.
- This is a local research prototype, not a production deployment.
