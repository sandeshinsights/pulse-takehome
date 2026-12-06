# NOTES

**Run:** `python -m eval.harness --engine {baseline,engine} [--mock] [--limit N] [--score-only]` →
`results/<engine>_report.{md,json}`; `python -m eval.compare` → `results/comparison.md`;
`python -m eval.retrieval_eval`; `python -m unittest discover -s tests`. Python 3.10+, `openai` only.

## Result (same harness, 60 messages, labels with overrides)

| | baseline (gpt-4o) | engine (gpt-4o-mini) |
|---|---|---|
| provider calls / message | 4.12 | **0.90** (54 × 1, 6 × 0) |
| USD / message | $0.00525 | **$0.00019** (~28× cheaper) |
| latency mean / p95 | 4.44 s / 7.06 s | **1.40 s / 2.23 s** |
| phone / name / branch recall (precision 100% in all cases) | 0% / 14% / 7% | **100% / 100% / 100%** |
| wrong phone numbers | 1 | **0** |
| correct refusal (unanswerable) / false refusal | 57% / 0% | **79% / 0%** |
| script match | 68% (0% on romanized) | **100%** |
| replies with an *invented* number (hand-adjudicated, see below) | 3 | **0** |

## Decisions and why
- **Measure first, without touching the baseline.** `eval/baseline_adapter.py` wraps `baseline.py`
  from outside to record per-call step, input/output tokens and latency; its token split cross-checks
  against the baseline's own sum on all 60 rows. The real run found that gpt-4o wraps the extraction
  JSON in ```json fences, `json.loads` fails, and a bare `except` drops it: **the baseline captured 0 of
  7 phones although the model extracted them** (verified by replaying c003).
- **One output contract, one scorer.** Both engines produce the same row shape; one `compute()`
  scores the headline and every slice. `--score-only` re-scores saved outputs for free, which made
  label fixes, metric fixes and price updates cost nothing.
- **Refusal is a structured field** (`declined`) for the engine; for the baseline's free text a
  phrase detector, which agrees with hand labels on 96.7% of its 60 replies (in-sample; c035, c055 differ).
- **Latency excludes rate-limit waiting.** The new account was capped at 3 RPM; the SDK's silent
  retries made calls look like 21 s. The adapter and engine own retries and record `wall_s` and `retries`.
- **Groundedness, two layers.** A deterministic number check, *strict* (KB context + business contacts)
  and *lenient* (+ customer's words), because lenient alone passes baseline c019, which told a haggling
  customer the price *is* their offer of NPR 60,000. Plus an offline LLM judge (below).

## What we deliberately did not use a model for
| Step | Baseline | Ours | Evidence |
|---|---|---|---|
| Lead extraction | model, temp 0.7, 60 calls | rules (`engine/extract.py`) | P = 100%, R = 100% on all fields, 0 wrong phones; 33 unit tests incl. synthetic traps not in the set |
| Language detection | model, 60 calls | Unicode ranges + 80 romanized function words | 60/60 lang_mode labels |
| Translation, shortening | 40 + 27 calls | inside the single call (script instruction, 350-char cap) | script match 68% → 100% |
| Retrieval | keyword overlap | BM25 + 100-term expansion dictionary, 0 calls | hit@5 72% → 100%; ne_deva 42% → 100%, ne_latin 70% → 100% |
| Lead-only / thanks replies | 4–5 calls | template in the customer's script, **0 calls** | 6/6 no-question messages skipped, 0 questions wrongly skipped; rule = no question cue + lead/thanks + top BM25 < 10 (no-question max 8.3; c016, a question without "?", scores 16.9) |

Remaining cost is one call: ~1,000 input tokens (5 chunks + prompt) and ~75 output.

## Label errors found, and how
Found on the first read by checking each reference answer against `kb/`, then confirmed by the harness
(each is in `eval/label_overrides.json` with evidence; every metric is reported with and without):
- **c041** reference says Plus is NPR 4,500; both price docs and c001/c021/c056 say 5,200.
- **c030** "42 days remaining" is an invented, account-specific answer labelled `kb_answerable: true`;
  it should be `false` (like c009/c032). Override moves false-refusal from 2.4% to 0%.
- **c009** labels order id `7781920334` as the phone: cue "Order id", and 77 is not a valid prefix.
  Our phone recall is 87.5% on original labels and 100% with the override: the label rewards the error.
- **c059** reference closes Dashain for five days; KB says the first day only.
- Note c041/c059 change no metric: we never score against `reference_answer`, *because* it has errors.
- **KB contradictions:** 03 says branches close "on the first day of Dashain (Ghatasthapana is a normal
  day)", but Ghatasthapana *is* the first day; `business_profile.json` says escalation Sun–Fri, KB 25
  says the landline is Mon–Fri. The refusal template omits hours rather than pick one.
- Judgement call, not overridden: c019 (negotiation) is `true` but c055 (negotiation) is `false`.

## Where it breaks (honest list)
- **Numeric check vs engine (86.7% strict vs baseline 91.7%).** All 8 engine flags are benign on
  inspection: 5 echoes of the customer's own phone, 2 correct derived numbers (9,000; 14 days), 1 echo of
  the customer's "50%". The baseline's flags include invented prices (c001 6,000/6,500; c002 6,700;
  c019 60,000). The metric can't tell an echo from a claim; it flags, a human or judge decides.
- **LLM judge is not validated yet.** gpt-4o-mini judge: baseline 80.0%, engine 87.8% supported. My
  spot check of the engine's 6 flags: 4 are judge errors (c002 correct sum, c019 75,000 is in the KB,
  c023/c044 correct hours). Until `eval/judge_gold.jsonl` is labelled (`python -m eval.judge --label`,
  then `--validate`), lean on the numeric check, as agreement is very likely below 85%.
- **Model errors that remain** (mostly Devanagari): c025 says sauna is at all branches; c028 omits the
  Jhamsikhel surcharge; c031 says 14-year-olds can't join (they can, with consent); c033/c037 still turn
  "not in the KB" into "no". Prompt v2 fixed this pattern in English and romanized (c054, c049), not here.
- **Temperature 0 is not deterministic:** an identical-prompt rerun moved correct refusal 71% → 79%
  (1 of 14 items). Single-run differences of one item are noise; v1 is kept in `results/engine_v1_*`.
- **The number guardrail is strict by design:** sums of two context numbers pass, other derived numbers
  ("last entry 21:15") get replaced by the safe refusal. Customer numbers are not exempt, so "we can't do
  60,000" could be refused (it was in v1, c019): a false refusal we accept over an invented price.
- **In-sample everywhere:** extraction rules, expansion dictionary and skip threshold were written while
  looking at these 60 messages. Synthetic unit tests cover generalisation for extraction only.
- Names without an introduction cue, branch spellings not in the dictionary, a phone split across
  messages, or someone else's number ("call my brother on 98...") are not handled.
- gpt-4o / gpt-4o-mini are marked deprecated on OpenAI's model pages (checked 2026-12-06); `ENGINE_MODEL`
  swaps the model, prices live in `eval/pricing.py`.

## With another week
1. Label the judge gold set (two annotators, kappa), validate, then iterate on judge-flagged replies.
2. A held-out set: paraphrases and new romanizations not seen while building rules and expansions.
3. Chunk-level relevance labels: doc-level recall hid that c019 missed the Premium row.
4. Route Devanagari to a stronger model only when needed (most remaining errors are there), measured
   against the 0.9-call budget; try retrieval of both language versions of a policy together.
5. Run the engine 5× and report means with spread, not single-run numbers.
6. Make the guardrail's arithmetic explicit (computed totals checked in code, not by the model).
