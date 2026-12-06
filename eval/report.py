"""Render a harness report dict as readable Markdown. Pure formatting, no scoring."""

from __future__ import annotations

FIELDS = ("name", "phone", "preferred_branch")


def _pct(x) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def _num(x, digits=2) -> str:
    return "n/a" if x is None else f"{x:.{digits}f}"


def _usd(x) -> str:
    return "n/a" if x is None else f"${x:.5f}"


def _headline_rows(m: dict) -> list[tuple[str, str]]:
    lf, rf, g, c = m["lead_fields"], m["refusal"], m["groundedness_numeric"], m["cost"]
    judge = m["groundedness_judge"]
    rows = [(f"{f} P / R", f"{_pct(lf[f]['precision'])} / {_pct(lf[f]['recall'])}") for f in FIELDS]
    rows += [
        ("wrong phone numbers (count)", str(lf["wrong_phone_count"])),
        ("correct refusal (kb_answerable=false)", f"{_pct(rf['correct_refusal_rate'])} (n={rf['n_unanswerable']})"),
        ("false refusal (kb_answerable=true)", f"{_pct(rf['false_refusal_rate'])} (n={rf['n_answerable']})"),
        ("no-question: did not refuse", f"{_pct(rf['no_question_did_not_refuse_rate'])} (n={rf['n_no_question']})"),
        ("0 unsupported numbers, strict (KB context only)", _pct(g["zero_unsupported_rate_strict"])),
        ("  strict, answered (non-refused) replies only", _pct(g["zero_unsupported_rate_strict_answered"])),
        ("0 unsupported numbers, lenient (+ customer's words)", _pct(g["zero_unsupported_rate_lenient"])),
        ("LLM judge: all claims supported", (_pct(judge["all_claims_supported_rate"]) + f" (n={judge['judged']}; {judge['validation']})") if judge else "not run"),
        ("script match", _pct(m["script"]["script_match_rate"])),
        ("latency mean / p95", f"{_num(m['latency']['mean_s'])} s / {_num(m['latency']['p95_s'])} s"),
        ("provider calls per message", _num(c["calls_per_message"])),
        ("tokens per message", _num(c["tokens_per_message"], 0)),
        ("cached share of input tokens", _pct(c.get("cached_input_share"))),
        ("cost per message", _usd(c["usd_per_message"])),
        ("cost total", _usd(c["usd_total"])),
        ("errors", str(m["errors"])),
    ]
    return rows


def _headline(report: dict) -> list[str]:
    a, b = _headline_rows(report["original_labels"]), _headline_rows(report["with_overrides"])
    lines = ["| Metric | Original labels | With overrides |", "|---|---|---|"]
    lines += [f"| {name} | {va} | {vb} |" for (name, va), (_, vb) in zip(a, b)]
    return lines


def _cost_table(m: dict) -> list[str]:
    c = m["cost"]
    lines = ["| Step | Calls | Calls/msg | Input tok | Output tok | USD | USD/msg |", "|---|---|---|---|---|---|---|"]
    for step, s in sorted(c["per_step"].items(), key=lambda kv: -kv[1]["usd"]):
        lines.append(f"| {step} | {s['calls']} | {s['calls_per_message']:.2f} | {s['input_tokens']} | "
                     f"{s['output_tokens']} | {_usd(s['usd'])} | {_usd(s['usd_per_message'])} |")
    lines.append(f"\nCalls-per-message distribution: `{c['calls_per_message_distribution']}`")
    if c["unpriced_models"]:
        lines.append(f"\nUnpriced models (cost shown as 0): {', '.join(c['unpriced_models'])}")
    return lines


def _slice_table(report: dict) -> list[str]:
    lines = ["| Slice | n | phone P/R | branch P/R | correct refusal | false refusal | 0-unsupported-num (strict) | script | calls/msg | USD/msg |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for name, m in report["slices_with_overrides"].items():
        lf, rf = m["lead_fields"], m["refusal"]
        lines.append(
            f"| {name} | {m['n']} | {_pct(lf['phone']['precision'])}/{_pct(lf['phone']['recall'])} | "
            f"{_pct(lf['preferred_branch']['precision'])}/{_pct(lf['preferred_branch']['recall'])} | "
            f"{_pct(rf['correct_refusal_rate'])} | {_pct(rf['false_refusal_rate'])} | "
            f"{_pct(m['groundedness_numeric']['zero_unsupported_rate_strict'])} | "
            f"{_pct(m['script']['script_match_rate'])} | {_num(m['cost']['calls_per_message'])} | "
            f"{_usd(m['cost']['usd_per_message'])} |")
    return lines


def _details(m: dict) -> list[str]:
    lines = ["### Numbers in replies that are not in the retrieved context (strict)"]
    lines += [f"- {o['id']}: {', '.join(o['unsupported_numbers'])}"
              + (f" (of which only in the customer's text: {', '.join(o['only_in_customer_text'])})" if o["only_in_customer_text"] else "")
              for o in m["groundedness_numeric"]["offenders_strict"]] or ["- none"]
    lines += ["", "### Script mismatches"]
    lines += [f"- {f['id']}: expected {f['expected']}, got {f['got']}" for f in m["script"]["failures"]] or ["- none"]
    lf = m["lead_fields"]
    lines += ["", "### Lead-field counts", "| Field | TP | FP | FN | wrong value | spurious |", "|---|---|---|---|---|---|"]
    lines += [f"| {f} | {lf[f]['tp']} | {lf[f]['fp']} | {lf[f]['fn']} | {lf[f]['wrong_value']} | {lf[f]['spurious']} |" for f in FIELDS]
    return lines


def _validation(report: dict) -> list[str]:
    lines = ["## Refusal measurement"]
    src = report["with_overrides"]["refusal"]["refusal_source"]
    lines.append(f"Refusal read from: **{', '.join(src)}**.")
    dv = report["refusal_detector_validation"]
    if dv.get("labelled"):
        lines.append(f"\nPhrase-detector accuracy on {dv['labelled']} hand-labelled replies: **{_pct(dv['accuracy'])}**"
                     f" (stale labels skipped: {dv['stale_labels_skipped']}).")
        lines += [f"- {d['id']}: hand label refused={d['gold']}, detector={d['detector']}" for d in dv["disagreements"]]
    sv = report["refusal_structured_vs_detector"]
    if sv:
        lines.append(f"\nStructured refusal field vs phrase detector agreement: {_pct(sv['agreement'])} (n={sv['n']}).")
    return lines


def _overrides(report: dict) -> list[str]:
    lines = ["## Label overrides applied"]
    for rid, fix in report["overrides_applied"].items():
        changes = ", ".join(f"{k}" for k in fix if k != "reason")
        lines.append(f"- **{rid}** ({changes}): {fix.get('reason', '')}")
    return lines if len(lines) > 1 else lines + ["- none"]


def render_markdown(report: dict) -> str:
    m = report["with_overrides"]
    title = f"# Eval report: `{report['engine']}`" + (" (MOCK run: placeholder replies)" if report["mock"] else "")
    parts = [
        title, "",
        f"Outputs: `{report['outputs_file']}` · models: {', '.join(report['models']) or 'n/a'} · "
        f"n={m['n']} · generated {report['generated_at']}",
        f"Prices checked {report['prices']['checked']} from {report['prices']['source']}.", "",
        "## Headline", *_headline(report), "",
        "## Cost by step (with overrides; cost does not depend on labels)", *_cost_table(m), "",
        *_validation(report), "",
        "## Slices (with overrides)", *_slice_table(report), "",
        "## Details (with overrides)", *_details(m), "",
        *_overrides(report), "",
    ]
    return "\n".join(parts)
