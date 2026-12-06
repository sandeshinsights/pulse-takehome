"""Pydantic models for data that crosses module boundaries."""

from __future__ import annotations

from pydantic import BaseModel, Field


class BotOutput(BaseModel):
    """What the single model call must return (enforced as a strict JSON schema).

    Field order matters: the model generates properties in schema order, so the
    decision (declined / answered_from_kb) comes BEFORE the reply text. With reply
    first, gpt-4.1-mini wrote "no information" and then set declined=false on 3 of
    14 unanswerable items (results/ablations.md, E3)."""
    declined: bool = Field(description="Decide first: true if the context does not answer what they asked (you will say you don't know / can't help)")
    answered_from_kb: bool = Field(description="True if the reply's facts come from the context")
    reply: str = Field(description="Reply to the customer, consistent with 'declined'")
    name: str | None = Field(description="Customer's name if stated in their message, else null")
    cited_chunks: list[str] = Field(description="Ids of the chunks you used")


class LeadFields(BaseModel):
    name: str | None = None
    phone: str | None = None
    preferred_branch: str | None = None

    def any(self) -> bool:
        return any(self.model_dump().values())


class Chunk(BaseModel):
    id: str    # "<doc>#<n>"
    doc: str   # kb file name, comparable with kb_doc_ids
    text: str  # includes the heading path, so a table row keeps its meaning


class RetrievalResult(BaseModel):
    chunks: list[Chunk] = []
    scores: list[float] = []

    @property
    def top_score(self) -> float:
        return self.scores[0] if self.scores else 0.0


class StepUsage(BaseModel):
    step: str
    model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cached_input_tokens: int = 0
    latency_s: float = 0.0
    retries: int = 0
    billed: bool = True


class EngineOutput(BaseModel):
    """One row per message: the contract eval/harness.py scores (see its docstring)."""
    id: str
    engine: str = "engine"
    reply: str = ""
    refused: bool | None = None
    answered_from_kb: bool | None = None
    lead_fields: LeadFields = LeadFields()
    detected_language: str | None = None
    retrieved_ids: list[str] = []
    retrieved_context: list[str] = []
    top_score: float = 0.0
    calls: list[StepUsage] = []
    guardrail_events: list[str] = []
    latency_s: float | None = None
    retries: int = 0
    error: str | None = None
