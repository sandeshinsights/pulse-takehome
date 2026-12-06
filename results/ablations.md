# Ablations

Each row compares an option against the simpler alternative using the same harness on the same 60
messages, with labels from `eval/label_overrides.json`. Single runs only: gpt-4o-mini at temperature 0
already varied by one item between identical runs (correct refusal 71% vs 79%, n=14), so differences
of one item are within noise.

| # | Option (vs simpler) | Metric before | Metric after | Kept | Why |
|---|---|---|---|---|---|
| C1 | LangChain `init_chat_model` + `with_structured_output(include_raw)` vs direct OpenAI SDK with a hand-written JSON schema | tokens/msg 1080, $0.000191/msg, mean/p95 1.40/2.23 s, correct/false refusal 78.6%/0.0%, lead recall 100%, script 100% | tokens/msg 1189 (+10%), $0.000206/msg (+8%), mean/p95 1.43/2.25 s, correct/false refusal 71.4%/2.5%, lead recall 100%, script 100% | yes (mandated) | No quality, cost or latency win: same calls and latency, +10% input tokens from the schema descriptions, and refusal moved by one item each way (within noise). Kept because the plan mandates it; it does give provider swapping via `.env` and a mock fake model. `usage_metadata` matches provider usage exactly (results/usage_check.txt). |
| C2 | Pydantic models at module boundaries (LeadFields, Chunk, RetrievalResult, StepUsage, EngineOutput, BotOutput) vs plain dicts/tuples | mock run: 0.90 calls/msg, lead P/R 100%; retrieval hit@5 100% | identical: 0.90 calls/msg, lead P/R 100%, hit@5 100%, 33/33 tests | yes (mandated) | Refactor with no metric change, as expected. Gains: typed contracts (`hits[0][1]` becomes `hits.top_score`), one schema (`BotOutput`) drives both the strict JSON output and validation. Cost: pydantic dependency, already pulled in by LangChain. |
