"""Retrieval recall@k against kb_doc_ids, by lang_mode, with and without query expansion.

    python -m eval.retrieval_eval        # -> results/retrieval_report.{json,md}, no provider calls

hit@k: at least one gold doc appears in the top-k chunks (gold lists often name the
English and Nepali version of the same policy; either one answers the question).
doc-recall@k: share of gold docs that appear. Only records with kb_doc_ids count.
Also reports the top-1 score on answerable vs unanswerable messages: that is the
evidence for the low-retrieval-score threshold used in the engine's guardrail.
"""

from __future__ import annotations

import json
import statistics

from eval.common import RESULTS, load_records
from eval.harness import apply_overrides, load_overrides
from engine.retrieve import Retriever

KS = (1, 3, 5)


def evaluate(retriever: Retriever, records: list[dict]) -> dict:
    groups: dict[str, list] = {}
    misses = []
    for rec in records:
        if not rec["kb_doc_ids"]:
            continue
        docs = [c.doc for c in retriever.search(rec["message"], k=max(KS)).chunks]
        gold = set(rec["kb_doc_ids"])
        row = {f"hit@{k}": bool(gold & set(docs[:k])) for k in KS}
        row |= {f"recall@{k}": len(gold & set(docs[:k])) / len(gold) for k in KS}
        for key in ("all", rec["lang_mode"]):
            groups.setdefault(key, []).append(row)
        if not row["hit@5"]:
            misses.append({"id": rec["id"], "lang_mode": rec["lang_mode"], "gold": sorted(gold), "got": docs})
    summary = {g: {"n": len(rows), **{m: round(statistics.mean(r[m] for r in rows), 3) for m in rows[0]}}
               for g, rows in sorted(groups.items())}
    return {"summary": summary, "misses_at_5": misses}


def score_separation(retriever: Retriever, records: list[dict]) -> dict:
    by_label: dict[str, list[float]] = {}
    for rec in records:
        by_label.setdefault(str(rec["kb_answerable"]), []).append(retriever.search(rec["message"], k=1).top_score)
    return {k: {"n": len(v), "min": min(v), "median": statistics.median(v), "max": max(v)} for k, v in sorted(by_label.items())}


def render(report: dict) -> str:
    lines = ["# Retrieval report (rank_bm25 BM25Okapi, heading chunks, no provider calls)", "",
             f"Chunks indexed: {report['chunks']}. Labels: with overrides.", ""]
    for variant in ("no_expansion", "with_expansion"):
        lines += [f"## {variant.replace('_', ' ')}", "| slice | n | hit@1 | hit@3 | hit@5 | recall@1 | recall@3 | recall@5 |", "|---|---|---|---|---|---|---|---|"]
        for g, s in report[variant]["summary"].items():
            lines.append(f"| {g} | {s['n']} | {s['hit@1']:.0%} | {s['hit@3']:.0%} | {s['hit@5']:.0%} | {s['recall@1']:.0%} | {s['recall@3']:.0%} | {s['recall@5']:.0%} |")
        misses = report[variant]["misses_at_5"]
        lines += ["", "Misses at k=5: " + (", ".join(f"{m['id']} ({m['lang_mode']})" for m in misses) or "none"), ""]
    lines += ["## Top-1 BM25 score by kb_answerable (for the guardrail threshold)", "| kb_answerable | n | min | median | max |", "|---|---|---|---|---|"]
    lines += [f"| {k} | {v['n']} | {v['min']} | {v['median']} | {v['max']} |" for k, v in report["score_by_answerable"].items()]
    return "\n".join(lines) + "\n"


def main() -> None:
    records = apply_overrides(load_records(), load_overrides())
    plain, expanded = Retriever(use_expansion=False), Retriever()
    report = {"chunks": len(expanded.chunks),
              "no_expansion": evaluate(plain, records),
              "with_expansion": evaluate(expanded, records),
              "score_by_answerable": score_separation(expanded, records)}
    (RESULTS / "retrieval_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    (RESULTS / "retrieval_report.md").write_text(render(report), encoding="utf-8", newline="\n")
    print(render(report))


if __name__ == "__main__":
    main()
