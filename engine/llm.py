"""The only module that talks to a model provider (via LangChain).

    ENGINE_MODEL=gpt-4.1-mini  ENGINE_PROVIDER=openai   (from .env; defaults shown;
    gpt-4.1-mini chosen in results/ablations.md rows E3, E3b)

* init_chat_model(...) at temperature 0, SDK retries off: we retry rate limits
  ourselves so latency excludes queueing time and retries are counted.
* with_structured_output(BotOutput, include_raw=True): parsed object plus the raw
  AIMessage, whose usage_metadata gives per-call tokens (scripts/check_usage.py
  checks it against the provider's raw numbers).
* One retry when parsing fails, counted as a billed call; None after two failures
  (the caller then sends the safe refusal).
* Mock mode uses GenericFakeChatModel, so the whole pipeline runs without a key.
  The fake model has no structured-output support, so we validate its JSON with
  the same pydantic schema and return the same {raw, parsed, parsing_error} shape.
"""

from __future__ import annotations

import itertools
import os
import time

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from engine.schemas import BotOutput, StepUsage
from engine.tracing import traced

RETRYABLE = {"RateLimitError", "APIConnectionError", "APITimeoutError", "InternalServerError"}
MOCK_JSON = BotOutput(reply="[mock reply]", answered_from_kb=True, declined=False,
                      name=None, cited_chunks=[]).model_dump_json()


def _usage(raw: AIMessage | None) -> tuple[int, int, int]:
    meta = (raw.usage_metadata if raw is not None else None) or {}
    cached = (meta.get("input_token_details") or {}).get("cache_read", 0) or 0
    return meta.get("input_tokens", 0), meta.get("output_tokens", 0), cached


class LLM:
    def __init__(self, mock: bool = False) -> None:
        self.mock = mock
        self.model = "mock" if mock else os.environ.get("ENGINE_MODEL", "gpt-4.1-mini")
        if mock:
            from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
            canned = (AIMessage(content=MOCK_JSON, usage_metadata={"input_tokens": 1000, "output_tokens": 40, "total_tokens": 1040})
                      for _ in itertools.count())
            self._chat = GenericFakeChatModel(messages=canned)
        else:
            from langchain.chat_models import init_chat_model
            chat = init_chat_model(self.model, model_provider=os.environ.get("ENGINE_PROVIDER", "openai"),
                                   temperature=0, max_retries=0, max_tokens=400)
            self._chat = chat.with_structured_output(BotOutput, include_raw=True)

    def _invoke(self, messages) -> dict:
        if self.mock:
            raw = self._chat.invoke(messages)
            try:
                return {"raw": raw, "parsed": BotOutput.model_validate_json(raw.content), "parsing_error": None}
            except Exception as exc:
                return {"raw": raw, "parsed": None, "parsing_error": exc}
        return self._chat.invoke(messages)

    def _call(self, messages) -> tuple[dict, float, int]:
        """Invoke with our own retry loop; returns (result, latency of the successful attempt, retries)."""
        retries = 0
        while True:
            t0 = time.perf_counter()
            try:
                return self._invoke(messages), time.perf_counter() - t0, retries
            except Exception as exc:
                if type(exc).__name__ not in RETRYABLE or retries >= 6:
                    raise
                retries += 1
                time.sleep(min(2 ** retries, 30))

    @traced("generate")
    def generate(self, system: str, user: str) -> tuple[BotOutput | None, list[StepUsage]]:
        messages = [SystemMessage(content=system), HumanMessage(content=user)]
        usages = []
        for step in ("generate", "generate_retry"):
            result, latency, retries = self._call(messages)
            tokens_in, tokens_out, cached = _usage(result.get("raw"))
            usages.append(StepUsage(step=step, model=self.model, input_tokens=tokens_in, output_tokens=tokens_out,
                                    cached_input_tokens=cached, latency_s=round(latency, 3), retries=retries))
            if result.get("parsed") is not None:
                return result["parsed"], usages
        return None, usages
