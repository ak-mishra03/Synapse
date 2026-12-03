from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(
    title="Synapse API",
    description="Backend API for graph-enhanced multi-hop scientific information retrieval.",
    version="0.1.0",
)

app.include_router(router)
