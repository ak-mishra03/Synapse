# Synapse

Graph-enhanced multi-hop scientific information retrieval.

Synapse is a research prototype for finding relevant passages across scientific papers and exposing relationships between research concepts. The initial milestone focuses on a reliable backend pipeline; the frontend is intentionally out of scope for the current milestone.

## Current milestone

- [x] Repository and backend scaffold
- [ ] PDF text extraction and passage chunking
- [ ] Paper and passage metadata storage
- [ ] Keyword retrieval
- [ ] Semantic retrieval
- [ ] Entity extraction and knowledge graph
- [ ] Graph-based multi-hop retrieval

Only mark a capability complete when it is implemented and tested.

## Backend setup

Requires Python 3.12.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

On Windows, activate the environment with `.venv\\Scripts\\activate`.

Open `http://127.0.0.1:8000/docs` for the API documentation and `http://127.0.0.1:8000/health` for the health check.

## Project structure

```text
backend/
  app/
    api/          # HTTP routes
    core/         # application configuration
    ingestion/    # PDF extraction and passage chunking
    models/       # API schemas and domain models
    retrieval/    # keyword and semantic retrieval
    graph/        # entity and graph construction
    storage/      # local prototype storage
  tests/
```

## Scope and limitations

The first milestone is a local research prototype, not a production deployment. Uploaded documents and indexes are stored locally. Do not commit research PDFs, generated indexes, credentials, or `.env` files to Git.
