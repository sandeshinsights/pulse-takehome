# NOTES

**Run** (Python 3.12, `pip install -r requirements.txt`, key in `.env`):
`python -m eval.harness --engine {baseline,engine} [--mock] [--limit N] [--score-only]` →
`results/<engine>_report.{md,json}` · `python -m eval.compare` → `results/comparison.md` ·
`python -m eval.retrieval_eval` · `python -m pytest` (130 tests, no key) · `uvicorn engine.api:app` (optional HTTP).
Every tool and technique is compared against the simpler option in **`results/ablations.md`**.
AI tools used and how: [AI_DISCLOSURE.md](AI_DISCLOSURE.md).

## Result (same harness, 60 messages, labels with overrides)

| | baseline (gpt-4o) | engine (gpt-4.1-mini) |
|---|---|---|
| provider calls / message | 4.12 | **0.90** (54 × 1, 6 × 0) |
| USD / message | $0.00525 | **$0.00059** (8.9× cheaper) |
| latency mean / p95 | 4.44 s / 7.06 s | **1.28 s / 1.78 s** |
| phone / name / branch recall (precision 100% everywhere) | 0% / 14% / 7% | **100% / 100% / 100%** |
| wrong phone numbers | 1 | **0** |
| correct refusal (14 unanswerable) / false refusal (40 answerable) | 57% / 0% | **100% / 2.5%** (c019) |
| script match | 68% (0% on romanized) | **100%** |
| replies with an *invented* number (hand-adjudicated) | 3 | **0** |

## Decisions and why
- **Measure first, without touching the baseline.** `eval/baseline_adapter.py` wraps `baseline.py` from
  outside and records step, tokens and latency per call. The real run showed gpt-4o wraps the extraction JSON
  in ```json fences, `json.loads` fails, and a bare `except` drops it: **the baseline captured 0 of 7 phones
  although the model extracted them** (replayed on c003).
- **One output contract, one scorer.** Both engines emit the same row; one `compute()` scores the headline
  and every slice (lang_mode, 8 tags). `--score-only` re-scores saved outputs for free, so label fixes,
  metric fixes and price changes cost nothing.
- **Refusal is a structured field** (`declined`) for the engine; for the baseline's free text, a phrase
  detector that agrees with labels on 96.7% of its 60 replies (Claude-written labels, see below).
- **Latency excludes rate-limit waiting.** At 3 RPM, the SDK's silent retries made calls look like 21 s; we
  own retries and record `wall_s` and `retries` separately.
- **Groundedness has two layers.** A deterministic number check: *strict* (KB context + business contacts)
  and *lenient* (+ the customer's words). Lenient alone passes baseline c019, which told a haggler the price
  *is* their NPR 60,000. The LLM judge we also built failed validation (see below).
- **Model: gpt-4.1-mini, decision fields before the reply** (ablations E3, E3b). With the reply first,
  gpt-4.1-mini wrote "no information" and then set `declined=false` (3 of 14). Putting `declined` first fixed it:
  100% / 2.5%. The same change broke gpt-4o-mini (37.5% false refusal), so we measured it on both. It costs
  2.9× gpt-4o-mini, but it fixes the hard Devanagari items (c028 total with surcharge, c031 age rule, c033/c037
  escalate instead of inventing "no").
- **Mandated tools, measured anyway** (C1–C4): LangChain `with_structured_output` = same calls and latency,
  +10% tokens from the schema, `usage_metadata` equal to the provider's raw usage (`results/usage_check.txt`).
  `phonenumbers` ties on the eval set but rejects 7 unallocated prefixes the regex accepts. `rank_bm25`
  ties the 20-line BM25.

## What we deliberately did not use a model for
| Step | Baseline | Ours | Evidence |
|---|---|---|---|
| Lead extraction | model, temp 0.7, 60 calls | rules + `phonenumbers` (`engine/extract.py`) | P = R = 100% on all fields, 0 wrong phones; pytest case per tricky item + synthetic traps |
| Language detection | model, 60 calls | Unicode ranges + romanized function words | 60/60 lang_mode labels |
| Translation, shortening | 40 + 27 calls | inside the one call (script instruction, 350-char cap) | script match 68% → 100% |
| Retrieval | keyword overlap | BM25 + ~100-term expansion dictionary, 0 calls | hit@5 72% → 100%; ne_deva 42 → 100%, ne_latin 70 → 100% |
| Lead-only / thank-you replies | 4–5 calls | template in the customer's script, **0 calls** | E5: forcing the model on these 6 items made 2 refuse ("I can't make calls") and 1 re-ask for given details; template 6/6 correct, 1.98 s → 0 s, 0/54 questions wrongly skipped |
| Embeddings / reranker (E1, E2) | – | **not used, not run** | hit@5 already 100%, hit@3 headroom 1 item; ~1–2 GB of local models for a 25-doc KB. Untested, not "proven useless" |
| Prompt caching (E4) | – | not adopted | static prefix ~550 tokens < 1,024 cache minimum; padding needs ≥93% hit rate to pay |

What's left is one call per question: ~1,200 input tokens (5 chunks + prompt) and ~80 output.

## Label errors found, and how
Found by checking each reference answer against `kb/`, then confirmed by the harness. Each one is in
`eval/label_overrides.json` with its evidence, and every metric is reported both with and without the overrides.
- **c009** labels the order id `7781920334` as the phone ("Order id" cue; 77 is not a valid prefix). On the
  original labels our phone recall is 87.5%, because the label rewards the error.
- **c030** "42 days remaining" is an invented, account-specific answer labelled `kb_answerable: true`.
- **c041** reference says Plus costs NPR 4,500, but both price docs and c001/c021/c056 say 5,200. **c059** closes Dashain
  for five days; the KB says the first day only. These two change no metric: we never score against
  `reference_answer`, *because* it has errors.
- **KB contradictions:** "close on the first day of Dashain (Ghatasthapana is a normal day)", but
  Ghatasthapana *is* the first day; the escalation hours in `business_profile.json` (Sun–Fri) don't match KB 25 (Mon–Fri). The refusal
  template leaves the hours out rather than pick one.
- A judgement call we did not override: c019 (negotiation) is labelled answerable, c055 (negotiation) is not.

## Where it breaks
- **The LLM judge failed validation, so we don't use its numbers.** On 20 gold replies (checked claim by claim
  against the full KB; 11 contain an unsupported claim) the gpt-4o-mini judge agrees **55%, kappa 0.15**
  (`results/judge_validation.json`). It passed invented prices (c002 5,500; c019 60,000), the sauna error
  (c025) and the wrong age rule (c031), and failed a correct sum (c028). Its 93.3% vs 80.0% is reported but
  marked NOT trusted; the numeric check plus hand-reading carry the groundedness claim. Of its 3 flags on the
  engine, only **c025** is real (sauna "at all branches"; it is at Baluwatar and Jhamsikhel only).
  *Caveat:* the gold labels (and the refusal-detector labels) were written by Claude, not by a human
  (`labelled_by` says so). They are KB-checked, but a human pass is still owed.
- **The numeric check rates the engine lower than the baseline (86.7% vs 91.7% strict), but every engine flag
  is benign:** 5 echo the customer's own phone, 2 are correct sums (9,000), 1 echoes their "50%". The
  baseline's flags include invented prices (c001 6,000/6,500; c002 6,700; c019 60,000). The metric can't tell
  an echo from a claim.
- **Temperature 0 is not deterministic:** an identical rerun moved correct refusal by 1 of 14 items. All
  results are single runs, so treat 1-item differences as noise.
- **The number guardrail is strict by design:** sums of two context numbers pass; other derived numbers are
  replaced by the safe refusal. The one false refusal (c019) quotes the correct NPR 75,000 while declining the
  60,000 offer. We accept that kind of false refusal over an invented price.
- **Everything is in-sample:** the extraction rules, expansion dictionary and skip threshold were written while looking at
  these 60 messages. Only extraction has synthetic tests for generalisation.
- **Not handled:** names without a cue ("Sita here"), branch spellings missing from the dictionary, a phone
  number split across messages, someone else's number ("call my brother on 98…").
- **Deprecated models:** OpenAI marks gpt-4o, gpt-4o-mini and gpt-4.1-mini as deprecated (checked 2026-12-06).
  `ENGINE_MODEL`/`ENGINE_PROVIDER` swap the model and `eval/pricing.py` holds the prices; rerun the harness to re-decide.

## Optional extras (measured, off the critical path)
LangSmith tracing behind `ENGINE_TRACING=1` (off = the original function, no wrapper; the off-switch
forces `LANGSMITH_TRACING=false` so customer messages never leave by accident). FastAPI `POST /reply` adds
+2.9 ms/request, returns 503 on provider failure, and keeps KB text out of the response.

## With another week
1. A usable judge: human labels from two annotators, then a stronger judge model and a per-claim
   prompt (list each claim, cite the supporting line), re-validated until agreement is at least 85%.
2. A held-out set of paraphrases and new romanizations, not seen while building rules and expansions.
3. Chunk-level relevance labels (doc-level recall hid that c019 missed the Premium row), then run E1/E2.
4. Five runs per configuration, with means and spread.
5. Check arithmetic in code: compute totals (plan + branch surcharge) deterministically and let the
   model only phrase them.
6. Per-branch amenity facts as structured data checked against the reply, which would catch c025's kind of error.
