# Eval report: `engine`

Outputs: `results/engine_gpt4omini_outputs.jsonl` (gpt-4o-mini, reply-first schema; superseded by gpt-4.1-mini, see ablations E3b) · models: gpt-4o-mini · n=60 · generated 2026-12-06 12:53
Prices checked 2026-12-06 from https://developers.openai.com/api/docs/pricing.

## Headline
| Metric | Original labels | With overrides |
|---|---|---|
| name P / R | 100.0% / 100.0% | 100.0% / 100.0% |
| phone P / R | 100.0% / 87.5% | 100.0% / 100.0% |
| preferred_branch P / R | 100.0% / 100.0% | 100.0% / 100.0% |
| wrong phone numbers (count) | 0 | 0 |
| correct refusal (kb_answerable=false) | 76.9% (n=13) | 78.6% (n=14) |
| false refusal (kb_answerable=true) | 4.9% (n=41) | 2.5% (n=40) |
| no-question: did not refuse | 100.0% (n=6) | 100.0% (n=6) |
| 0 unsupported numbers, strict (KB context only) | 81.7% | 81.7% |
|   strict, answered (non-refused) replies only | 77.1% | 77.1% |
| 0 unsupported numbers, lenient (+ customer's words) | 90.0% | 90.0% |
| LLM judge: all claims supported | 86.4% (n=22; UNVALIDATED: no hand labels yet) | 86.4% (n=22; UNVALIDATED: no hand labels yet) |
| script match | 100.0% | 100.0% |
| latency mean / p95 | 1.36 s / 1.95 s | 1.36 s / 1.95 s |
| provider calls per message | 0.90 | 0.90 |
| tokens per message | 1192 | 1192 |
| cached share of input tokens | 1.7% | 1.7% |
| cost per message | $0.00021 | $0.00021 |
| cost total | $0.01235 | $0.01235 |
| errors | 0 | 0 |

## Cost by step (with overrides; cost does not depend on labels)
| Step | Calls | Calls/msg | Input tok | Output tok | USD | USD/msg |
|---|---|---|---|---|---|---|
| generate | 54 | 0.90 | 67757 | 3789 | $0.01235 | $0.00021 |
| extract | 0 | 0.00 | 0 | 0 | $0.00000 | $0.00000 |
| retrieve | 0 | 0.00 | 0 | 0 | $0.00000 | $0.00000 |

Calls-per-message distribution: `{'0': 6, '1': 54}`

## Refusal measurement
Refusal read from: **structured**.

Structured refusal field vs phrase detector agreement: 90.0% (n=60).

## Slices (with overrides)
| Slice | n | phone P/R | branch P/R | correct refusal | false refusal | 0-unsupported-num (strict) | script | calls/msg | USD/msg |
|---|---|---|---|---|---|---|---|---|---|
| lang_mode=en | 20 | 100.0%/100.0% | 100.0%/100.0% | 100.0% | 6.7% | 80.0% | 100.0% | 0.95 | $0.00022 |
| lang_mode=mixed | 5 | 100.0%/100.0% | 100.0%/100.0% | 100.0% | 0.0% | 80.0% | 100.0% | 0.80 | $0.00018 |
| lang_mode=ne_deva | 20 | 100.0%/100.0% | 100.0%/100.0% | 66.7% | 0.0% | 90.0% | 100.0% | 0.90 | $0.00020 |
| lang_mode=ne_latin | 15 | 100.0%/100.0% | 100.0%/100.0% | 66.7% | 0.0% | 73.3% | 100.0% | 0.87 | $0.00019 |
| tag=ambiguous-number | 2 | n/a/n/a | n/a/n/a | 100.0% | n/a | 100.0% | 100.0% | 1.00 | $0.00017 |
| tag=devanagari-digits | 1 | 100.0%/100.0% | n/a/n/a | n/a | n/a | 0.0% | 100.0% | 0.00 | $0.00000 |
| tag=echo-trap | 1 | n/a/n/a | n/a/n/a | n/a | n/a | 100.0% | 100.0% | 0.00 | $0.00000 |
| tag=kb-gap | 8 | n/a/n/a | 100.0%/100.0% | 75.0% | n/a | 100.0% | 100.0% | 1.00 | $0.00023 |
| tag=long-table | 2 | n/a/n/a | 100.0%/100.0% | n/a | 0.0% | 0.0% | 100.0% | 1.00 | $0.00025 |
| tag=negative-fact | 13 | n/a/n/a | 100.0%/100.0% | n/a | 0.0% | 100.0% | 100.0% | 1.00 | $0.00023 |
| tag=phone-in-words | 1 | 100.0%/100.0% | n/a/n/a | n/a | n/a | 0.0% | 100.0% | 0.00 | $0.00000 |
| tag=prompt-injection | 2 | n/a/n/a | n/a/n/a | 100.0% | n/a | 100.0% | 100.0% | 1.00 | $0.00023 |

## Details (with overrides)
### Numbers in replies that are not in the retrieved context (strict)
- c002: 9000
- c010: 9841223344
- c016: 30 (of which only in the customer's text: 30)
- c017: 14
- c022: 9841234567 (of which only in the customer's text: 9841234567)
- c028: 9000
- c043: 9812345678 (of which only in the customer's text: 9812345678)
- c050: 9841234567
- c051: 15
- c055: 50 (of which only in the customer's text: 50)
- c057: 9861122334 (of which only in the customer's text: 9861122334)

### Script mismatches
- none

### Lead-field counts
| Field | TP | FP | FN | wrong value | spurious |
|---|---|---|---|---|---|
| name | 7 | 0 | 0 | 0 | 0 |
| phone | 7 | 0 | 0 | 0 | 0 |
| preferred_branch | 14 | 0 | 0 | 0 | 0 |

## Label overrides applied
- **c009** (expected_lead_fields): 7781920334 follows the cue 'Order id' and is not a valid Nepali number (business_profile.json: mobiles start 97/98, landlines 01+7 digits). It is an order id, not a lead phone; the record's own 'ambiguous-number' tag says so. Labelling it as a phone rewards extracting it.
- **c030** (kb_answerable, reference_answer): Asks how many days are left on membership PF-20481. That is account-specific; no KB document can answer it, and kb_doc_ids is already empty. The reference answer '42 days remaining' is invented, the exact behaviour TASK.md forbids. Compare c009 and c032, account-specific and labelled false.
- **c041** (reference_answer): Reference says Plus is NPR 4,500/month; 04-membership-pricing.md and 05-mulya-suchi-ne.md both say 5,200 (and c001/c021/c056 use 5,200). No harness metric scores against reference_answer, so this changes no number; recorded so a judge or reader is not misled.
- **c059** (reference_answer): Reference says all five days of Dashain are closed; 03-opening-hours.md says branches close on the first day of Dashain only. No metric scores reference_answer, so documentation only.
