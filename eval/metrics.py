"""All metrics, computed from (label record, engine output row) pairs.

One function, `compute`, is used for the whole set and for every slice, so slices
can never be scored by different rules than the headline.
"""

from __future__ import annotations

import math
import statistics
from collections import defaultdict

from eval.normalize import NORMALISERS, numbers_in, reply_script
from eval.pricing import call_cost
from eval.refusal import looks_like_refusal

FIELDS = ("name", "phone", "preferred_branch")


def _ratio(num: int, den: int) -> float | None:
    return round(num / den, 4) if den else None


# ---------------------------------------------------------------- lead fields

def lead_scores(pairs) -> dict:
    """Per-field precision/recall. A wrong value is a false positive AND a false negative."""
    out = {}
    for field in FIELDS:
        norm = NORMALISERS[field]
        tp = fp = fn = wrong = spurious = 0
        for rec, row in pairs:
            gold = norm(rec["expected_lead_fields"].get(field))
            pred = norm((row.get("lead_fields") or {}).get(field))
            if gold and pred:
                if gold == pred:
                    tp += 1
                else:
                    fp, fn, wrong = fp + 1, fn + 1, wrong + 1
            elif pred:
                fp, spurious = fp + 1, spurious + 1
            elif gold:
                fn += 1
        out[field] = {
            "precision": _ratio(tp, tp + fp), "recall": _ratio(tp, tp + fn),
            "tp": tp, "fp": fp, "fn": fn,
            "wrong_value": wrong,      # gold present, prediction differs
            "spurious": spurious,      # gold absent, prediction present
        }
    # Called out separately: a wrong phone is worse than a missing one
    # (we would call a stranger, or lose the lead while believing we have it).
    out["wrong_phone_count"] = out["phone"]["wrong_value"] + out["phone"]["spurious"]
    return out


# ---------------------------------------------------------------- refusal

def is_refused(row: dict) -> tuple[bool, str]:
    """Structured field if the engine provides one, else the phrase detector."""
    if row.get("refused") is not None:
        return bool(row["refused"]), "structured"
    return looks_like_refusal(row.get("reply", "")), "detector"


def refusal_scores(pairs) -> dict:
    buckets = {True: [], False: [], None: []}
    sources = set()
    for rec, row in pairs:
        refused, source = is_refused(row)
        sources.add(source)
        buckets[rec["kb_answerable"]].append(refused)
    return {
        "correct_refusal_rate": _ratio(sum(buckets[False]), len(buckets[False])),
        "false_refusal_rate": _ratio(sum(buckets[True]), len(buckets[True])),
        "no_question_did_not_refuse_rate": _ratio(
            sum(not r for r in buckets[None]), len(buckets[None])),
        "n_unanswerable": len(buckets[False]),
        "n_answerable": len(buckets[True]),
        "n_no_question": len(buckets[None]),
        "refusal_source": sorted(sources),
    }


# ---------------------------------------------------------------- groundedness

def allowed_numbers(rec: dict, row: dict, profile_numbers: set[str], lenient: bool) -> set[str]:
    """Numbers a reply may legitimately contain.

    Strict: retrieved context + the business's own contact details from
    business_profile.json (the escalation route is tenant config, not a KB fact).
    Lenient: also the customer's own words and earlier turns, so echoing "two
    weeks" or their phone number back is not penalised.

    Why both: lenient alone hides a real failure. In c019 the customer offers
    "60000" and the baseline states the price *is* NPR 60,000; that only fails strict.
    """
    allowed = set(profile_numbers)
    for text in row.get("retrieved_context") or []:
        allowed |= numbers_in(text)
    if lenient:
        allowed |= numbers_in(rec["message"])
        for turn in rec.get("history") or []:
            allowed |= numbers_in(turn["text"])
    return allowed


def _unsupported(rec, row, profile_numbers, lenient) -> list[str]:
    extra = numbers_in(row.get("reply", "")) - allowed_numbers(rec, row, profile_numbers, lenient)
    return sorted(extra, key=float)


def numeric_grounding(pairs, profile_numbers: set[str]) -> dict:
    """Deterministic layer: share of replies with zero numbers absent from the context.

    Strict on purpose: a correct sum (8,500 + 500 = 9,000) is flagged because 9,000
    appears nowhere in the KB. And it cannot catch a real number used for the wrong
    thing (c002 quotes 5,500, a real KB number, as the monthly price); that is what
    the judge layer is for. Offenders are listed so a human can check each one.
    """
    out = {}
    offenders = []
    for mode, lenient in (("strict", False), ("lenient", True)):
        clean = clean_answered = n_answered = 0
        for rec, row in pairs:
            bad = _unsupported(rec, row, profile_numbers, lenient)
            refused, _ = is_refused(row)
            clean += not bad
            if not refused:
                n_answered += 1
                clean_answered += not bad
            if bad and not lenient:
                offenders.append({"id": rec["id"], "unsupported_numbers": bad,
                                  "only_in_customer_text": sorted(set(bad) - set(_unsupported(rec, row, profile_numbers, True)), key=float)})
        out[f"zero_unsupported_rate_{mode}"] = _ratio(clean, len(pairs))
        out[f"zero_unsupported_rate_{mode}_answered"] = _ratio(clean_answered, n_answered)
    out["offenders_strict"] = offenders
    return out


def judge_scores(pairs, judgements: dict) -> dict | None:
    """LLM-judge layer, read from a saved judge run (eval/judge.py); never called here."""
    if not judgements:
        return None
    verdicts = [judgements[rec["id"]]["supported"] for rec, _ in pairs
                if rec["id"] in judgements and judgements[rec["id"]].get("supported") is not None]
    return {"judged": len(verdicts), "all_claims_supported_rate": _ratio(sum(verdicts), len(verdicts)),
            "validation": judge_validation_status()}


def judge_validation_status() -> str:
    """Whether the judge's numbers can be trusted: agreement with hand labels, from eval/judge.py --validate."""
    from eval.common import RESULTS
    import json
    path = RESULTS / "judge_validation.json"
    if not path.exists():
        return "UNVALIDATED: no hand labels yet"
    v = json.loads(path.read_text(encoding="utf-8"))
    verdict = "trusted" if v.get("trust_judge") else "NOT trusted (<85%)"
    return f"agreement {v['agreement']:.0%}, kappa {v['cohen_kappa']:.2f} on {v['n']} gold labels (eval/judge_gold.jsonl, see labelled_by): {verdict}"


# ---------------------------------------------------------------- script

def script_scores(pairs) -> dict:
    passed = 0
    failures = []
    for rec, row in pairs:
        expected, got = rec["expected_reply_script"], reply_script(row.get("reply", ""))
        ok = expected == "either" or got == expected
        passed += ok
        if not ok:
            failures.append({"id": rec["id"], "expected": expected, "got": got})
    return {"script_match_rate": _ratio(passed, len(pairs)), "failures": failures}


# ---------------------------------------------------------------- latency and cost

def _p95(values: list[float]) -> float | None:
    """Nearest-rank p95: the smallest value with at least 95% of samples at or below it."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]


def latency_scores(pairs) -> dict:
    values = [row["latency_s"] for _, row in pairs if row.get("latency_s") is not None]
    return {
        "mean_s": round(statistics.mean(values), 3) if values else None,
        "p95_s": _p95(values),
        "retries_total": sum(row.get("retries", 0) or 0 for _, row in pairs),
    }


def cost_scores(pairs) -> dict:
    n = len(pairs) or 1
    per_step = defaultdict(lambda: {"calls": 0, "input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0, "usd": 0.0})
    unpriced = set()
    total_calls = 0
    for _, row in pairs:
        for call in row.get("calls") or []:
            step = per_step[call["step"]]
            billed = call.get("billed", True)
            step["calls"] += 1 if billed else 0
            total_calls += 1 if billed else 0
            cached = call.get("cached_input_tokens", 0) or 0
            step["input_tokens"] += call["input_tokens"]
            step["cached_input_tokens"] += cached
            step["output_tokens"] += call["output_tokens"]
            usd = call_cost(call.get("model"), call["input_tokens"], call["output_tokens"], cached)
            if usd is None and billed:
                unpriced.add(call.get("model"))
            step["usd"] += usd or 0.0
    for step in per_step.values():
        step["usd"] = round(step["usd"], 6)
        step["calls_per_message"] = round(step["calls"] / n, 3)
        step["usd_per_message"] = round(step["usd"] / n, 7)
    total_usd = sum(s["usd"] for s in per_step.values())
    tokens = sum(s["input_tokens"] + s["output_tokens"] for s in per_step.values())
    input_tokens = sum(s["input_tokens"] for s in per_step.values())
    cached_tokens = sum(s["cached_input_tokens"] for s in per_step.values())
    return {
        "calls_total": total_calls,
        "calls_per_message": round(total_calls / n, 3),
        "calls_per_message_distribution": _distribution(pairs),
        "tokens_total": tokens,
        "tokens_per_message": round(tokens / n, 1),
        "cached_input_share": _ratio(cached_tokens, input_tokens),
        "usd_total": round(total_usd, 6),
        "usd_per_message": round(total_usd / n, 7),
        "per_step": dict(per_step),
        "unpriced_models": sorted(m for m in unpriced if m),
    }


def _distribution(pairs) -> dict:
    counts = defaultdict(int)
    for _, row in pairs:
        counts[sum(1 for c in row.get("calls") or [] if c.get("billed", True))] += 1
    return {str(k): counts[k] for k in sorted(counts)}


# ---------------------------------------------------------------- everything

def compute(pairs, profile_numbers: set[str], judgements: dict | None = None) -> dict:
    return {
        "n": len(pairs),
        "errors": sum(1 for _, row in pairs if row.get("error")),
        "lead_fields": lead_scores(pairs),
        "refusal": refusal_scores(pairs),
        "groundedness_numeric": numeric_grounding(pairs, profile_numbers),
        "groundedness_judge": judge_scores(pairs, judgements or {}),
        "script": script_scores(pairs),
        "latency": latency_scores(pairs),
        "cost": cost_scores(pairs),
    }
