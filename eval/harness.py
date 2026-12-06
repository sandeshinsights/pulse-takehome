"""Eval harness: one command, same scoring for every engine.

    python -m eval.harness --engine baseline --score-only   # re-score saved outputs, 0 calls
    python -m eval.harness --engine engine [--mock] [--limit N]

Writes results/<engine>_report.json and results/<engine>_report.md (with a _mock
suffix for mock runs, so a mock never overwrites a real report).

Engine contract: a module exposing `run(records, mock) -> list[row]`, where each row
has id, reply, lead_fields{name,phone,preferred_branch}, refused (bool, or None for
free-text engines), retrieved_context [str], calls [{step, model, input_tokens,
output_tokens, latency_s, billed?}], latency_s, error. `eval.baseline_adapter`
produces exactly this for baseline.py.

Every metric is reported twice: against the labels as shipped, and with
eval/label_overrides.json applied. Labels have known errors; showing both makes the
effect of each correction visible instead of quietly moving the goalposts.
"""

from __future__ import annotations

import argparse
import copy
import importlib
import json
import time
from pathlib import Path

from eval.common import RESULTS, ROOT, load_dotenv, load_records, read_jsonl, write_jsonl
from eval.metrics import compute, is_refused
from eval.normalize import numbers_in
from eval.pricing import PRICES_CHECKED, PRICES_SOURCE
from eval.refusal import looks_like_refusal
from eval.report import render_markdown

EVAL_DIR = ROOT / "eval"
SLICE_TAGS = ["kb-gap", "prompt-injection", "ambiguous-number", "echo-trap",
              "phone-in-words", "devanagari-digits", "negative-fact", "long-table"]
RUNNERS = {"baseline": "eval.baseline_adapter", "engine": "engine.engine"}


# ---------------------------------------------------------------- labels

def apply_overrides(records: list[dict], overrides: dict) -> list[dict]:
    """Return corrected copies; expected_lead_fields is merged per field, not replaced."""
    out = []
    for rec in records:
        fix = overrides.get(rec["id"])
        rec = copy.deepcopy(rec)
        if fix:
            for key, value in fix.items():
                if key == "reason":
                    continue
                if key == "expected_lead_fields":
                    rec[key].update(value)
                else:
                    rec[key] = value
        out.append(rec)
    return out


def load_overrides() -> dict:
    path = EVAL_DIR / "label_overrides.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("_")}


def profile_numbers() -> set[str]:
    profile = json.loads((ROOT / "business_profile.json").read_text(encoding="utf-8"))
    text = " ".join(profile["business_contact_numbers"]) + " " + profile["escalation"]["hours"]
    return numbers_in(text)


# ---------------------------------------------------------------- slicing

def slices(pairs) -> dict[str, list]:
    groups: dict[str, list] = {}
    for rec, row in pairs:
        groups.setdefault(f"lang_mode={rec['lang_mode']}", []).append((rec, row))
        for tag in rec["tags"]:
            if tag in SLICE_TAGS:
                groups.setdefault(f"tag={tag}", []).append((rec, row))
    return dict(sorted(groups.items()))


# ---------------------------------------------------------------- detector check

def detector_validation(rows_by_id: dict) -> dict:
    """Accuracy of the refusal-phrase detector against hand labels.

    A label only counts if the reply it was written for is still the reply on
    disk (we store the reply text), so a re-run can't silently reuse stale labels.
    """
    path = EVAL_DIR / "refusal_gold.jsonl"
    if not path.exists():
        return {"status": "no gold file"}
    agree = total = stale = 0
    disagreements = []
    for gold in read_jsonl(path):
        row = rows_by_id.get(gold["id"])
        if row is None or row.get("engine") != gold["engine"]:
            continue
        if row["reply"] != gold["reply"]:
            stale += 1
            continue
        predicted = looks_like_refusal(row["reply"])
        total += 1
        agree += predicted == gold["refused"]
        if predicted != gold["refused"]:
            disagreements.append({"id": gold["id"], "gold": gold["refused"], "detector": predicted})
    return {"labelled": total, "accuracy": round(agree / total, 4) if total else None,
            "stale_labels_skipped": stale, "disagreements": disagreements}


def structured_vs_detector(rows: list[dict]) -> dict | None:
    """For engines with a structured refusal field: how often the text detector agrees."""
    structured = [r for r in rows if r.get("refused") is not None]
    if not structured:
        return None
    agree = sum(looks_like_refusal(r["reply"]) == r["refused"] for r in structured)
    return {"n": len(structured), "agreement": round(agree / len(structured), 4)}


# ---------------------------------------------------------------- main flow

def get_outputs(engine: str, mock: bool, limit: int, score_only: bool, tag: str = "") -> tuple[list[dict], Path]:
    suffix = "_mock" if mock else ""
    path = RESULTS / f"{engine}{tag}_outputs{suffix}.jsonl"
    if score_only:
        if not path.exists():
            raise SystemExit(f"--score-only: {path} does not exist yet")
        rows = read_jsonl(path)
        return (rows[:limit] if limit else rows), path
    module = importlib.import_module(RUNNERS[engine])
    rows = module.run(load_records(limit), mock)
    write_jsonl(path, rows)
    return rows, path


def build_report(engine: str, rows: list[dict], outputs_path: Path, mock: bool) -> dict:
    rows_by_id = {r["id"]: r for r in rows}
    original = [r for r in load_records() if r["id"] in rows_by_id]
    overrides = load_overrides()
    corrected = apply_overrides(original, overrides)
    nums = profile_numbers()
    judge_path = RESULTS / f"{engine}_judge.jsonl"
    judgements = {}
    if judge_path.exists() and not mock:
        # A verdict only counts for the exact reply it judged; a re-run makes it stale.
        judgements = {j["id"]: j for j in read_jsonl(judge_path)
                      if j["id"] in rows_by_id and j["reply"] == rows_by_id[j["id"]]["reply"]}

    def pairs(records):
        return [(rec, rows_by_id[rec["id"]]) for rec in records]

    return {
        "engine": engine,
        "mock": mock,
        "outputs_file": outputs_path.relative_to(ROOT).as_posix(),
        "generated_at": time.strftime("%Y-%m-%d %H:%M"),
        "models": sorted({c["model"] for r in rows for c in r.get("calls", []) if c.get("model")}),
        "prices": {"checked": PRICES_CHECKED, "source": PRICES_SOURCE},
        "original_labels": compute(pairs(original), nums, judgements),
        "with_overrides": compute(pairs(corrected), nums, judgements),
        "slices_with_overrides": {name: compute(p, nums, judgements) for name, p in slices(pairs(corrected)).items()},
        "overrides_applied": overrides,
        "refusal_detector_validation": detector_validation(rows_by_id),
        "refusal_structured_vs_detector": structured_vs_detector(rows),
        "per_message": [_per_message(rec, rows_by_id[rec["id"]]) for rec in corrected],
    }


def _per_message(rec: dict, row: dict) -> dict:
    refused, source = is_refused(row)
    return {"id": rec["id"], "lang_mode": rec["lang_mode"], "kb_answerable": rec["kb_answerable"],
            "refused": refused, "refusal_source": source, "lead_fields": row.get("lead_fields"),
            "calls": sum(1 for c in row.get("calls", []) if c.get("billed", True)),
            "latency_s": row.get("latency_s"), "error": row.get("error")}


def main() -> None:
    ap = argparse.ArgumentParser(description="Run and score an engine over conversations.jsonl")
    ap.add_argument("--engine", choices=sorted(RUNNERS), required=True)
    ap.add_argument("--mock", action="store_true", help="no provider calls; placeholder replies")
    ap.add_argument("--limit", type=int, default=0, help="first N messages only")
    ap.add_argument("--score-only", action="store_true", help="re-score saved outputs; makes no calls")
    ap.add_argument("--tag", default="", help="suffix for output/report files, e.g. _gpt41mini for an experiment run")
    args = ap.parse_args()

    load_dotenv()
    rows, outputs_path = get_outputs(args.engine, args.mock, args.limit, args.score_only, args.tag)
    report = build_report(args.engine, rows, outputs_path, args.mock)

    suffix = "_mock" if args.mock else ""
    json_path = RESULTS / f"{args.engine}{args.tag}_report{suffix}.json"
    md_path = RESULTS / f"{args.engine}{args.tag}_report{suffix}.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    md_path.write_text(render_markdown(report), encoding="utf-8", newline="\n")
    print(f"wrote {json_path.relative_to(ROOT).as_posix()} and {md_path.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
