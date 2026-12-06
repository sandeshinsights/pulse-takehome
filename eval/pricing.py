"""Provider list prices in USD per 1M tokens.

Source: https://developers.openai.com/api/docs/pricing (standard tier, not batch,
no cached-input discount), checked 2026-12-06. Both gpt-4o models were marked
"Deprecated" on their model pages on that date. If a price changes, update it here
and re-score with `--score-only`: no provider calls are needed.
"""

PRICES_CHECKED = "2026-12-06"
PRICES_SOURCE = "https://developers.openai.com/api/docs/pricing"

PRICES_PER_1M = {
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
}


def call_cost(model: str | None, input_tokens: int, output_tokens: int) -> float | None:
    """USD for one call, or None when the model is unpriced (e.g. mock runs)."""
    price = PRICES_PER_1M.get(model or "")
    if price is None:
        return None
    return (input_tokens * price["input"] + output_tokens * price["output"]) / 1_000_000
