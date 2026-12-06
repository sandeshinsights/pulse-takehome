# Use of AI tools

I used AI assistants for this take-home, as the submission guidelines ask me to disclose.

## Which tools, for what

| Tool | Used for |
|---|---|
| **Claude (claude.ai)** | Turning the task, the job description and my background into a staged plan (baseline → eval harness → extraction → retrieval → generation → notes), and later a revised plan in which every tool must earn its place with a number. |
| **Claude Code** (Anthropic's coding agent, in my terminal) | Writing most of the code, tests and docs to that plan, running the eval harness, and drafting NOTES.md. Commits it helped write carry a `Co-Authored-By: Claude` line. |
| **OpenAI models** (gpt-4o, gpt-4o-mini, gpt-4.1-mini) | Part of the system under test, not authoring help: the baseline, the engine's single generation call, and the LLM judge. |

## How I worked with it

- **Stage by stage, with a gate.** Each stage ended with the diff, how to run it and the measured
  result. I reviewed it and asked questions before allowing the next stage.
- **Decisions I made:**
  - Use OpenAI as the provider.
  - Cap total API spend at $5, with approval required before any large run.
  - Adopt LangChain, `rank_bm25` and `phonenumbers` as the plan mandated, but still measure each one
    against the simpler option (`results/ablations.md`).
  - Skip local embeddings and the reranker (E1/E2). They need about 1–2 GB of models for a 25-document KB,
    with almost no headroom left to gain.
  - Make gpt-4.1-mini the model tried against gpt-4o-mini.
  - Choose quality over the 5-hour cap.
- **Rules I set for the assistant:**
  - Never change `baseline.py`.
  - Never invent KB facts in code or tests.
  - Never commit `.env`.
  - Every technique must be justified by a number, or recorded as untested.

## Where AI produced judgement calls, and how that is marked

- **Label errors** (c009, c030, c041, c059) and the KB contradictions were first flagged by the assistant
  while checking references against `kb/`. Each override in `eval/label_overrides.json` cites the KB
  passage behind it, and every metric is reported with and without the overrides.
- **Gold labels for validating the judge and the refusal detector** (`eval/judge_gold.jsonl`,
  `eval/refusal_gold.jsonl`) were written by Claude after checking each claim against the KB. They are
  not human labels, and each record's `labelled_by` field says so. Measured against them, the LLM judge
  failed validation (55% agreement, kappa 0.15), so NOTES.md does not rely on it. A human labelling pass
  is the first item under "with another week".

## What I am accountable for

I have read the code and can explain:
- every design decision;
- every number in `results/comparison.md` and `results/ablations.md`;
- every limitation listed in NOTES.md.

All results come from the harness in this repository and can be regenerated with
`python -m eval.harness --engine {baseline,engine} --score-only`.
