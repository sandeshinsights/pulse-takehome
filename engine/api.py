"""Thin HTTP wrapper around the engine. Not required by the task; shows the library
drops into a service unchanged.

    uvicorn engine.api:app --port 8000            # real model (key from .env)
    ENGINE_MOCK=1 uvicorn engine.api:app          # no key, placeholder replies

    POST /reply  {"message": "...", "history": [{"role": "bot", "text": "..."}]}
    GET  /health

Design notes:
* Retriever (BM25 index) and model client are built once at startup, not per request.
* The endpoint is a plain `def`, so FastAPI runs the blocking model call in its
  threadpool instead of stalling the event loop.
* The response is a public model: no retrieved KB text or chunk ids leak into the
  client contract; `EngineOutput` stays internal (the harness reads that).
* Provider failure -> 503, so the caller can retry; we never return an empty reply as 200.
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from engine.engine import handle
from engine.llm import LLM
from engine.retrieve import Retriever
from engine.schemas import LeadFields
from eval.common import load_dotenv

STATE: dict = {}


class Turn(BaseModel):
    role: Literal["customer", "bot"]
    text: str = Field(max_length=4000)


class ReplyRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[Turn] = Field(default_factory=list, max_length=20)


class ReplyResponse(BaseModel):
    reply: str
    refused: bool | None
    lead_fields: LeadFields
    detected_language: str | None
    provider_calls: int
    latency_s: float | None
    guardrail_events: list[str]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    load_dotenv()
    STATE["retriever"] = Retriever()
    STATE["llm"] = LLM(mock=os.environ.get("ENGINE_MOCK") == "1")
    yield
    STATE.clear()


app = FastAPI(title="Pulse Fitness reply engine", lifespan=lifespan)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model": STATE["llm"].model}


@app.post("/reply", response_model=ReplyResponse)
def reply(req: ReplyRequest) -> ReplyResponse:
    history = [t.model_dump() for t in req.history]
    try:
        out = handle(req.message, history, STATE["retriever"], STATE["llm"])
    except Exception as exc:  # provider outage, auth, quota
        raise HTTPException(status_code=503, detail=f"model provider unavailable: {type(exc).__name__}") from exc
    return ReplyResponse(
        reply=out.reply, refused=out.refused, lead_fields=out.lead_fields,
        detected_language=out.detected_language, provider_calls=sum(1 for c in out.calls if c.billed),
        latency_s=out.latency_s, guardrail_events=out.guardrail_events)
