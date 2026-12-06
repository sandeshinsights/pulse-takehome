"""Pydantic models for data that crosses module boundaries."""

from __future__ import annotations

from pydantic import BaseModel, Field


class BotOutput(BaseModel):
    """What the single model call must return (enforced as a strict JSON schema)."""
    reply: str = Field(description="Reply to the customer")
    answered_from_kb: bool = Field(description="True if the reply's facts come from the context")
    declined: bool = Field(description="True if the reply says you don't know / can't help with what they asked")
    name: str | None = Field(description="Customer's name if stated in their message, else null")
    cited_chunks: list[str] = Field(description="Ids of the chunks you used")


class StepUsage(BaseModel):
    step: str
    model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cached_input_tokens: int = 0
    latency_s: float = 0.0
    retries: int = 0
    billed: bool = True
