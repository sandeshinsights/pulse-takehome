"""Run baseline.py unchanged, but record what each provider call cost.

baseline.py adds every call's input and output tokens into one number per turn,
which makes it impossible to price (input and output tokens cost different amounts)
or to attribute cost to a step. Rather than edit baseline.py, which would make the
before/after comparison something you'd have to take on trust, this module wraps it
from the outside:

* `Provider.complete` is shadowed on the instance so each call is timed and tagged
  with its step (extract / generate / language / translate / shorten). The step is
  recognised from the prompt template it was built from.
* The SDK's create() is shadowed so we read the provider's own input/output token
  split from the response. The response itself passes through untouched.
* `baseline.retrieve` is wrapped so the harness can see the full retrieved text,
  which the groundedness check needs. The baseline only logs chunk headers.

Every behaviour (prompts, temperature 0.7, model, retrieval, control flow) is the
baseline's own. The one runner-level difference: an exception on one message is
recorded and the run continues, so one transient API error does not cost the
other 59 results.

Usage:
    python -m eval.baseline_adapter --mock
    python -m eval.baseline_adapter            # real run -> results/baseline_outputs.jsonl
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time

from eval.common import RESULTS, ROOT, load_dotenv, load_records, write_jsonl

sys.path.insert(0, str(ROOT))
import baseline  # noqa: E402  (needs the repo root on sys.path)

# First line of each baseline template -> step name.
_STEP_MARKERS = [
    ("You are a data extraction assistant", "extract"),
    ("What language is this message written in", "language"),
    ("You are a helpful customer support assistant", "generate"),
    ("Rewrite the reply below", "shorten"),
    ("Translate the reply below", "translate"),
]


def classify_step(prompt: str) -> str:
    for marker, step in _STEP_MARKERS:
        if prompt.startswith(marker):
            return step
    return "unknown"


class CallRecorder:
    """Collects one entry per billed provider call for the current message."""

    def __init__(self, provider: baseline.Provider) -> None:
        self.provider = provider
        self.calls: list[dict] = []
        self._last_split: tuple[int, int] | None = None
        self._wrap_sdk()
        self._wrap_complete()

    def reset(self) -> None:
        self.calls = []

    def _wrap_sdk(self) -> None:
        """Shadow the SDK's create() to read the token split and to own retries.

        Why we own retries: the SDK retries rate-limit errors silently with ~20 s
        backoff, so a rate-limited run reports queueing time as model latency (we
        saw 21 s/call on a 3-RPM account). Retrying here lets us count retries and
        time only the successful attempt. Failed 429 attempts are not billed.
        """
        if self.provider.mock:
            return
        self.provider._client = self.provider._client.with_options(max_retries=0)
        if self.provider.name == "openai":
            resource = self.provider._client.chat.completions
            split = lambda r: (r.usage.prompt_tokens, r.usage.completion_tokens) if r.usage else (0, 0)
        else:
            resource = self.provider._client.messages
            split = lambda r: (r.usage.input_tokens, r.usage.output_tokens)
        original = resource.create

        def create(*args, **kwargs):
            self._retries, self._waited = 0, 0.0
            while True:
                t0 = time.perf_counter()
                try:
                    resp = original(*args, **kwargs)
                except Exception as exc:
                    wait = _retry_wait(exc, self._retries)
                    if wait is None:
                        raise
                    self._retries += 1
                    self._waited += wait
                    time.sleep(wait)
                    continue
                self._attempt_s = time.perf_counter() - t0
                self._last_split = split(resp)
                return resp

        resource.create = create

    def _wrap_complete(self) -> None:
        original = self.provider.complete

        def complete(prompt: str, usage: baseline.Usage, temperature: float = 0.7) -> str:
            self._last_split, self._attempt_s, self._retries, self._waited = None, None, 0, 0.0
            t0 = time.perf_counter()
            out = original(prompt, usage, temperature)
            wall = time.perf_counter() - t0
            if self._last_split is None:  # mock: same approximation the baseline uses
                self._last_split = (baseline._approx_tokens(prompt), 40)
            self.calls.append({
                "step": classify_step(prompt),
                "model": self.provider.model,
                "input_tokens": self._last_split[0],
                "output_tokens": self._last_split[1],
                # Successful attempt only; wall_s includes any rate-limit waiting.
                "latency_s": round(self._attempt_s if self._attempt_s is not None else wall, 3),
                "wall_s": round(wall, 3),
                "retries": self._retries,
            })
            return out

        self.provider.complete = complete


_RETRYABLE = {"RateLimitError", "APIConnectionError", "APITimeoutError", "InternalServerError"}
MAX_RETRIES = 8


def _retry_wait(exc: Exception, attempt: int) -> float | None:
    """Seconds to wait before retrying, or None if the error should propagate.

    "No credits" also arrives as a 429. Usually retrying is pointless, but right
    after a top-up OpenAI returns it intermittently while billing state propagates,
    so we allow 3 slow retries and then fail: a truly empty account still stops fast.
    Otherwise honour the server's retry-after, else exponential backoff.
    """
    if type(exc).__name__ not in _RETRYABLE or attempt >= MAX_RETRIES:
        return None
    if "insufficient_quota" in str(exc) or "no credits" in str(exc):
        return 10.0 if attempt < 3 else None
    headers = getattr(getattr(exc, "response", None), "headers", None) or {}
    for key, scale in (("retry-after-ms", 0.001), ("retry-after", 1.0)):
        try:
            return float(headers[key]) * scale + 0.25
        except (KeyError, TypeError, ValueError):
            pass
    return min(2.0 ** attempt, 30.0)


def _instrument_retrieve(sink: dict) -> None:
    original = baseline.retrieve

    def retrieve(query, kb, top_k=5):
        t0 = time.perf_counter()
        chunks = original(query, kb, top_k)
        sink["latency_s"] = round(time.perf_counter() - t0, 4)
        sink["chunks"] = chunks
        return chunks

    baseline.retrieve = retrieve


def run(records: list[dict], mock: bool) -> list[dict]:
    """Return one output row per record in the shared engine-output schema."""
    provider = baseline.Provider(mock=mock)
    recorder = CallRecorder(provider)
    retrieved: dict = {}
    _instrument_retrieve(retrieved)
    kb = baseline.load_kb()

    rows = []
    for i, rec in enumerate(records, 1):
        recorder.reset()
        retrieved.clear()
        conversation = baseline.Conversation(history=list(rec.get("history") or []))
        try:
            out = baseline.handle_message(provider, kb, conversation, rec["message"])
            error = None
        except Exception as exc:  # recorded, not swallowed: the harness reports errors
            out, error = {"reply": "", "lead_fields": {}, "latency_s": None}, repr(exc)
        row = _to_row(rec, out, recorder.calls, retrieved, provider, error)
        rows.append(row)
        print(f"[{i}/{len(records)}] {rec['id']} calls={row['provider_calls']} "
              f"tokens={row['total_tokens']} {row['latency_s']}s" + (f" ERROR {error}" if error else ""))
        if len(rows) >= 3 and all(r["error"] for r in rows[-3:]):
            # Three failures in a row is an outage or a billing/auth problem, not a
            # flaky message; stop rather than record 60 empty rows.
            sys.exit(f"Stopping: last 3 messages failed. Last error: {error}")
    return rows


def _to_row(rec, out, calls, retrieved, provider, error) -> dict:
    chunks = retrieved.get("chunks") or []
    steps = list(calls)
    steps.insert(1 if steps else 0, {  # retrieval runs between extract and generate
        "step": "retrieve", "model": None, "input_tokens": 0, "output_tokens": 0,
        "latency_s": retrieved.get("latency_s", 0.0), "billed": False,
    })
    total = sum(c["input_tokens"] + c["output_tokens"] for c in calls)
    waited = sum(c.get("wall_s", 0) - c["latency_s"] for c in calls)
    wall = out.get("latency_s")
    return {
        "id": rec["id"],
        "engine": "baseline",
        "provider": provider.name,
        "model": provider.model,
        "reply": out.get("reply", ""),
        "lead_fields": out.get("lead_fields", {}),
        "refused": None,  # baseline has no structured refusal; harness uses a phrase detector
        "detected_language": out.get("detected_language"),
        "retrieved_ids": [c.split("\n", 1)[0].strip("[]") for c in chunks],
        "retrieved_context": [c.split("\n", 1)[1] if "\n" in c else c for c in chunks],
        "calls": steps,
        "provider_calls": len(calls),
        "total_tokens": total,
        # Cross-check: our per-call split must add up to the baseline's own lump sum.
        "accounting_matches_baseline": total == out.get("total_tokens", total),
        # Pipeline latency with rate-limit waiting removed; wall clock kept alongside.
        "latency_s": round(wall - waited, 3) if wall is not None else None,
        "latency_wall_s": wall,
        "retries": sum(c.get("retries", 0) for c in calls),
        "error": error,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    load_dotenv()
    rows = run(load_records(args.limit), args.mock)
    default = "baseline_outputs_mock.jsonl" if args.mock else "baseline_outputs.jsonl"
    out_path = ROOT / args.out if args.out else RESULTS / default
    write_jsonl(out_path, rows)

    calls = [r["provider_calls"] for r in rows]
    print(f"\nprovider calls: {sum(calls)} total, {statistics.mean(calls):.2f}/message, "
          f"distribution {dict(sorted({c: calls.count(c) for c in calls}.items()))}")
    print(f"accounting matches baseline lump sum: {all(r['accounting_matches_baseline'] for r in rows)}")
    print(f"errors: {sum(1 for r in rows if r['error'])}, "
          f"rate-limit/transient retries: {sum(r.get('retries', 0) for r in rows)}")
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
