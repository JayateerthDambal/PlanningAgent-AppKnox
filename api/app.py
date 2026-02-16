from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import chat, conversations, plans, summary
from app.persistence import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once at startup — make sure tables exist before the first request hits
    init_db()
    yield


app = FastAPI(
    title="Planning Agent API",
    description="Conversational planning agent — create plans, refine them through dialogue, track versions.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(conversations.router)
app.include_router(chat.router)
app.include_router(plans.router)
app.include_router(summary.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
