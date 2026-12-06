"""Provider list prices in USD per 1M tokens.

Source: https://developers.openai.com/api/docs/pricing (standard tier, not batch),
checked 2026-12-06. Cached input (provider prompt caching) is billed at the
"cached" rate. Both gpt-4o models were marked
"Deprecated" on their model pages on that date. If a price changes, update it here
and re-score with `--score-only`: no provider calls are needed.
"""

PRICES_CHECKED = "2026-12-06"
PRICES_SOURCE = "https://developers.openai.com/api/docs/pricing"

PRICES_PER_1M = {
    "gpt-4o": {"input": 2.50, "cached": 1.25, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "cached": 0.075, "output": 0.60},
    # https://developers.openai.com/api/docs/models/gpt-4.1-mini, checked 2026-12-06 (also marked deprecated)
    "gpt-4.1-mini": {"input": 0.40, "cached": 0.10, "output": 1.60},
}


def call_cost(model: str | None, input_tokens: int, output_tokens: int, cached_tokens: int = 0) -> float | None:
    """USD for one call, or None when the model is unpriced (e.g. mock runs).
    cached_tokens are part of input_tokens (as providers report them)."""
    price = PRICES_PER_1M.get(model or "")
    if price is None:
        return None
    fresh = input_tokens - cached_tokens
    return (fresh * price["input"] + cached_tokens * price.get("cached", price["input"])
            + output_tokens * price["output"]) / 1_000_000
