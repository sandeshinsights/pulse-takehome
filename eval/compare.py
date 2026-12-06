"""Side-by-side comparison of two harness reports (labels with overrides).

    python -m eval.compare [--a baseline] [--b engine]   # -> results/comparison.md, no calls
"""

from __future__ import annotations

import argparse
import json

from eval.common import RESULTS
from eval.report import FIELDS, _num, _pct, _usd

ROWS = [
    *[(f"{f} precision", lambda m, f=f: _pct(m["lead_fields"][f]["precision"])) for f in FIELDS],
    *[(f"{f} recall", lambda m, f=f: _pct(m["lead_fields"][f]["recall"])) for f in FIELDS],
    ("wrong phone numbers", lambda m: str(m["lead_fields"]["wrong_phone_count"])),
    ("correct refusal (unanswerable)", lambda m: _pct(m["refusal"]["correct_refusal_rate"])),
    ("false refusal (answerable)", lambda m: _pct(m["refusal"]["false_refusal_rate"])),
    ("no-question: did not refuse", lambda m: _pct(m["refusal"]["no_question_did_not_refuse_rate"])),
    ("0 unsupported numbers (strict)", lambda m: _pct(m["groundedness_numeric"]["zero_unsupported_rate_strict"])),
    ("0 unsupported numbers (lenient)", lambda m: _pct(m["groundedness_numeric"]["zero_unsupported_rate_lenient"])),
    ("LLM judge: all claims supported (NOT trusted: 55% agreement with gold labels)", lambda m: _pct((m["groundedness_judge"] or {}).get("all_claims_supported_rate"))),
    ("script match", lambda m: _pct(m["script"]["script_match_rate"])),
    ("latency mean", lambda m: f"{_num(m['latency']['mean_s'])} s"),
    ("latency p95", lambda m: f"{_num(m['latency']['p95_s'])} s"),
    ("provider calls / message", lambda m: _num(m["cost"]["calls_per_message"])),
    ("tokens / message", lambda m: _num(m["cost"]["tokens_per_message"], 0)),
    ("USD / message", lambda m: _usd(m["cost"]["usd_per_message"])),
    ("USD total (60 messages)", lambda m: _usd(m["cost"]["usd_total"])),
]
SLICE_ROWS = [("correct refusal", lambda m: _pct(m["refusal"]["correct_refusal_rate"])),
              ("false refusal", lambda m: _pct(m["refusal"]["false_refusal_rate"])),
              ("script match", lambda m: _pct(m["script"]["script_match_rate"])),
              ("phone recall", lambda m: _pct(m["lead_fields"]["phone"]["recall"])),
              ("0 unsupported numbers (strict)", lambda m: _pct(m["groundedness_numeric"]["zero_unsupported_rate_strict"]))]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="baseline")
    ap.add_argument("--b", default="engine")
    args = ap.parse_args()
    ra, rb = (json.loads((RESULTS / f"{e}_report.json").read_text(encoding="utf-8")) for e in (args.a, args.b))
    a, b = ra["with_overrides"], rb["with_overrides"]
    lines = [f"# {args.a} vs {args.b}", "",
             f"Same harness, same 60 messages, labels with `eval/label_overrides.json` (original-label numbers are in each report). "
             f"Models: {args.a} = {', '.join(ra['models'])}; {args.b} = {', '.join(rb['models'])}.", "",
             f"| Metric | {args.a} | {args.b} |", "|---|---|---|"]
    lines += [f"| {name} | {fn(a)} | {fn(b)} |" for name, fn in ROWS]
    lines += ["", "## By language mode", f"| lang_mode | metric | {args.a} | {args.b} |", "|---|---|---|---|"]
    for key in sorted(k for k in ra["slices_with_overrides"] if k.startswith("lang_mode")):
        sa, sb = ra["slices_with_overrides"][key], rb["slices_with_overrides"][key]
        lines += [f"| {key.split('=')[1]} (n={sa['n']}) | {name} | {fn(sa)} | {fn(sb)} |" for name, fn in SLICE_ROWS]
    out = RESULTS / "comparison.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
