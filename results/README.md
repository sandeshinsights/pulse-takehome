# results/

| File | What it is |
|---|---|
| `comparison.md` | **Baseline vs final engine**, every metric, by lang_mode (`python -m eval.compare`) |
| `ablations.md` | **Every tool/technique vs the simpler option**, kept or dropped, with numbers |
| `baseline_outputs.jsonl`, `baseline_report.{md,json}`, `baseline_judge.jsonl` | baseline.py (gpt-4o), real run, via `eval/baseline_adapter.py` |
| `engine_outputs.jsonl`, `engine_report.{md,json}` | **Final engine**: gpt-4.1-mini, decision-first schema, rank_bm25, LangChain |
| `retrieval_report.{md,json}` | recall@1/3/5 and hit@k by lang_mode, with and without query expansion |
| `usage_check.txt` | LangChain `usage_metadata` vs provider raw usage on 3 real calls (C1) |
| `engine_v1_*` | First engine prompt (before "absence is not a no"); superseded |
| `engine_sdk_*` | Direct OpenAI SDK instead of LangChain, gpt-4o-mini (ablation C1) |
| `engine_gpt4omini_*` | gpt-4o-mini, LangChain, rank_bm25, reply-first schema (E3 baseline) |
| `engine_gpt41mini_*` | gpt-4.1-mini, reply-first schema (E3) |
| `engine_flagfirst_*` | gpt-4o-mini, decision-first schema (E3b: over-refuses) |
| `engine_route_deva_*` | Simulated routing: ne_deva from gpt-4.1-mini run, rest from gpt-4o-mini (E3, 0 calls) |
| `comparison_e3_models.md` | gpt-4o-mini vs gpt-4.1-mini side by side (reply-first schema) |
| `engine_judge.jsonl`, `engine_sdk_judge.jsonl` | LLM-judge verdicts; harness ignores verdicts whose reply text no longer matches |

All reports can be regenerated without provider calls: `python -m eval.harness --engine <name> [--tag <suffix>] --score-only`.
