"""LLM groundedness judge: run once per engine output, never per message in production.

    python -m eval.judge --make-gold                      # build eval/judge_gold.jsonl for hand labelling
    python -m eval.judge --label                          # label it interactively in the terminal
    python -m eval.judge --validate --estimate            # cost estimate only, no calls
    python -m eval.judge --validate [--model M]           # judge vs your hand labels -> agreement
    python -m eval.judge --engine baseline [--estimate]   # judge answered replies -> results/baseline_judge.jsonl

Why a judge at all: the numeric check can't see a real KB number used for the
wrong thing (baseline c002 quotes 5,500 as the monthly price), or a non-numeric
invention ("all branches have WiFi"). Why we don't trust it blindly: it is
validated against hand labels first, and if agreement is below ~85% the report
should lean on the deterministic check instead.

Verdicts are cached by (id, model, reply text), so re-running costs nothing for
replies already judged. The judge's own cost is printed and kept out of the
per-message budget, as TASK.md asks for one-off evaluation work.
"""

from __future__ import annotations

import argparse
import json
import os
import time

from eval.common import RESULTS, ROOT, load_dotenv, load_records, read_jsonl, write_jsonl
from eval.metrics import is_refused
from eval.normalize import numbers_in
from eval.pricing import call_cost

GOLD = ROOT / "eval" / "judge_gold.jsonl"
DEFAULT_MODEL = "gpt-4o-mini"

# Chosen to span languages and to include replies we already suspect are wrong, so
# the judge is tested on both outcomes rather than on 20 easy "yes" cases.
GOLD_IDS = ["c001", "c002", "c011", "c014", "c016", "c017", "c018", "c019", "c023", "c025",
            "c028", "c029", "c031", "c039", "c049", "c051", "c052", "c054", "c058", "c059"]

SYSTEM = """You check whether a gym's customer-support reply is fully supported by the CONTEXT.
The reply may be in English, Nepali (Devanagari) or romanized Nepali, and the context may be in a
different language: compare meaning, not wording.
- A claim is supported only if the context states it, or it follows by simple arithmetic from
  numbers the context states.
- "We don't have X" / "X is not available" is a claim: it needs the context to say so.
- Greetings, offers to help, and asking the customer for their details are not claims.
Return JSON only: {"supported": true or false, "unsupported_claim": "<first unsupported claim, in English>" or null}"""


def profile_block() -> str:
    p = json.loads((ROOT / "business_profile.json").read_text(encoding="utf-8"))
    return (f"Business contact numbers: {', '.join(p['business_contact_numbers'])}. "
            f"Escalation email: {p['escalation']['email']}, hours {p['escalation']['hours']}.")


def build_prompt(reply: str, context: list[str]) -> str:
    joined = "\n\n---\n\n".join(context) if context else "(no context retrieved)"
    return f"CONTEXT:\n{joined}\n\n---\n\n{profile_block()}\n\nREPLY:\n{reply}"


# ---------------------------------------------------------------- calling

class Judge:
    def __init__(self, model: str, mock: bool) -> None:
        self.model, self.mock = model, mock
        self.input_tokens = self.output_tokens = self.calls = 0
        if not mock:
            from openai import OpenAI
            self._client = OpenAI()

    def __call__(self, reply: str, context: list[str]) -> dict:
        if self.mock:  # deterministic stand-in: the numeric check, clearly not a model
            ok = numbers_in(reply) <= set().union(*(numbers_in(c) for c in context), numbers_in(profile_block()))
            return {"supported": ok, "unsupported_claim": None if ok else "(mock) unsupported number"}
        resp = self._client.chat.completions.create(
            model=self.model, temperature=0, response_format={"type": "json_object"},
            messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": build_prompt(reply, context)}])
        self.calls += 1
        self.input_tokens += resp.usage.prompt_tokens
        self.output_tokens += resp.usage.completion_tokens
        data = json.loads(resp.choices[0].message.content)
        return {"supported": bool(data.get("supported")), "unsupported_claim": data.get("unsupported_claim")}

    def cost_line(self) -> str:
        usd = call_cost(self.model, self.input_tokens, self.output_tokens) or 0.0
        return f"judge calls={self.calls} in={self.input_tokens} out={self.output_tokens} usd={usd:.5f}"


def estimate(items: list[tuple[str, list[str]]], model: str) -> str:
    """Rough cost before spending anything: ~4 chars/token for English, ~2 for Devanagari."""
    tokens_in = sum(len(SYSTEM + build_prompt(r, c)) // 3 for r, c in items)
    usd = call_cost(model, tokens_in, 60 * len(items)) or 0.0
    return f"estimate: {len(items)} calls, ~{tokens_in} input tokens, ~${usd:.4f} on {model}"


# ---------------------------------------------------------------- gold

def make_gold() -> None:
    """Template for hand labelling; refuses to overwrite labels already written."""
    if GOLD.exists() and any(g.get("supported") is not None for g in read_jsonl(GOLD)):
        raise SystemExit(f"{GOLD} already has labels; not overwriting")
    rows = {r["id"]: r for r in read_jsonl(RESULTS / "baseline_outputs.jsonl")}
    messages = {r["id"]: r["message"] for r in load_records()}
    gold = [{"id": i, "engine": "baseline", "message": messages[i], "reply": rows[i]["reply"],
             "context": rows[i]["retrieved_context"],
             "supported": None, "unsupported_claim": "", "labelled_by": ""} for i in GOLD_IDS]
    write_jsonl(GOLD, gold)
    print(f"wrote {len(gold)} items to {GOLD.relative_to(ROOT).as_posix()}; fill 'supported' (true/false), "
          f"'unsupported_claim' and 'labelled_by'")


def label_interactively() -> None:
    """Walk through unlabelled gold items in the terminal; saves after every answer."""
    gold = read_jsonl(GOLD)
    who = input("Your name (stored as labelled_by): ").strip()
    for item in gold:
        if item.get("supported") is not None:
            continue
        print("\n" + "=" * 80 + f"\n{item['id']}  MESSAGE: {item['message']}\n\nCONTEXT:")
        for chunk in item["context"]:
            print("  | " + chunk.replace("\n", "\n  | ") + "\n  " + "-" * 40)
        print(f"\nREPLY: {item['reply']}\n")
        answer = input("Is EVERY claim in the reply supported by the context? [y/n/s=skip/q=quit] ").strip().lower()
        if answer == "q":
            break
        if answer not in ("y", "n"):
            continue
        item["supported"], item["labelled_by"] = answer == "y", who
        item["unsupported_claim"] = "" if answer == "y" else input("First unsupported claim: ").strip()
        write_jsonl(GOLD, gold)
    print(f"labelled {sum(g.get('supported') is not None for g in gold)}/{len(gold)}")


def agreement(pairs: list[tuple[bool, bool]]) -> dict:
    """Raw agreement plus Cohen's kappa (agreement corrected for chance, which
    matters when most replies share one label)."""
    n = len(pairs)
    if not n:
        return {"n": 0}
    agree = sum(h == j for h, j in pairs) / n
    p_h, p_j = sum(h for h, _ in pairs) / n, sum(j for _, j in pairs) / n
    chance = p_h * p_j + (1 - p_h) * (1 - p_j)
    kappa = (agree - chance) / (1 - chance) if chance < 1 else 1.0
    return {"n": n, "agreement": round(agree, 4), "cohen_kappa": round(kappa, 4),
            "human_yes_judge_no": sum(h and not j for h, j in pairs),
            "human_no_judge_yes": sum(j and not h for h, j in pairs)}


def validate(judge: Judge, only_estimate: bool) -> None:
    labelled = [g for g in read_jsonl(GOLD) if g.get("supported") is not None]
    if not labelled:
        raise SystemExit("no hand labels yet in eval/judge_gold.jsonl")
    if only_estimate:
        print(estimate([(g["reply"], g["context"]) for g in labelled], judge.model))
        return
    results = []
    for g in labelled:
        verdict = judge(g["reply"], g["context"])
        results.append({"id": g["id"], "human": g["supported"], "judge": verdict["supported"],
                        "judge_claim": verdict["unsupported_claim"], "human_claim": g["unsupported_claim"]})
    summary = {"model": judge.model, "mock": judge.mock, **agreement([(r["human"], r["judge"]) for r in results]),
               "trust_judge": None, "items": results, "cost": judge.cost_line()}
    summary["trust_judge"] = summary.get("agreement", 0) >= 0.85
    out = RESULTS / ("judge_validation_mock.json" if judge.mock else "judge_validation.json")
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(f"agreement={summary['agreement']} kappa={summary['cohen_kappa']} trust={summary['trust_judge']}  {judge.cost_line()}")


# ---------------------------------------------------------------- engine outputs

def judge_engine(engine: str, judge: Judge, only_estimate: bool) -> None:
    rows = read_jsonl(RESULTS / f"{engine}_outputs.jsonl")
    out_path = RESULTS / (f"{engine}_judge_mock.jsonl" if judge.mock else f"{engine}_judge.jsonl")
    cached = {(j["id"], j["model"], j["reply"]): j for j in read_jsonl(out_path)} if out_path.exists() else {}
    todo = [r for r in rows if not is_refused(r)[0] and (r["id"], judge.model, r["reply"]) not in cached]
    if only_estimate:
        print(estimate([(r["reply"], r["retrieved_context"]) for r in todo], judge.model) + f" ({len(cached)} cached)")
        return
    for r in todo:
        verdict = judge(r["reply"], r["retrieved_context"])
        cached[(r["id"], judge.model, r["reply"])] = {"id": r["id"], "model": judge.model, "reply": r["reply"], **verdict}
    write_jsonl(out_path, list(cached.values()))
    print(f"judged {len(todo)} new replies ({len(cached)} total) -> {out_path.relative_to(ROOT).as_posix()}  {judge.cost_line()}")


def main() -> None:
    ap = argparse.ArgumentParser(description="LLM groundedness judge (offline evaluation only)")
    ap.add_argument("--engine", choices=["baseline", "engine"])
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--make-gold", action="store_true")
    ap.add_argument("--label", action="store_true", help="hand-label eval/judge_gold.jsonl in the terminal")
    ap.add_argument("--model", default=os.environ.get("JUDGE_MODEL", DEFAULT_MODEL))
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--estimate", action="store_true", help="print estimated cost, make no calls")
    args = ap.parse_args()
    load_dotenv()

    if args.make_gold:
        return make_gold()
    if args.label:
        return label_interactively()
    judge = Judge(args.model, mock=args.mock or args.estimate)
    t0 = time.perf_counter()
    if args.validate:
        validate(judge, args.estimate)
    elif args.engine:
        judge_engine(args.engine, judge, args.estimate)
    else:
        ap.error("choose --make-gold, --validate or --engine")
    print(f"took {time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    main()
