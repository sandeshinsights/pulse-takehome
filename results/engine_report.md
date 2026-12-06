# Eval report: `engine`

Outputs: `results/engine_outputs.jsonl` · models: gpt-4.1-mini · n=60 · generated 2026-12-06 13:04
Prices checked 2026-12-06 from https://developers.openai.com/api/docs/pricing.

## Headline
| Metric | Original labels | With overrides |
|---|---|---|
| name P / R | 100.0% / 100.0% | 100.0% / 100.0% |
| phone P / R | 100.0% / 87.5% | 100.0% / 100.0% |
| preferred_branch P / R | 100.0% / 100.0% | 100.0% / 100.0% |
| wrong phone numbers (count) | 0 | 0 |
| correct refusal (kb_answerable=false) | 100.0% (n=13) | 100.0% (n=14) |
| false refusal (kb_answerable=true) | 4.9% (n=41) | 2.5% (n=40) |
| no-question: did not refuse | 100.0% (n=6) | 100.0% (n=6) |
| 0 unsupported numbers, strict (KB context only) | 86.7% | 86.7% |
|   strict, answered (non-refused) replies only | 84.4% | 84.4% |
| 0 unsupported numbers, lenient (+ customer's words) | 93.3% | 93.3% |
| LLM judge: all claims supported | 93.3% (n=45; agreement 55%, kappa 0.15 on 20 gold labels (eval/judge_gold.jsonl, see labelled_by): NOT trusted (<85%)) | 93.3% (n=45; agreement 55%, kappa 0.15 on 20 gold labels (eval/judge_gold.jsonl, see labelled_by): NOT trusted (<85%)) |
| script match | 100.0% | 100.0% |
| latency mean / p95 | 1.28 s / 1.78 s | 1.28 s / 1.78 s |
| provider calls per message | 0.90 | 0.90 |
| tokens per message | 1280 | 1280 |
| cached share of input tokens | 0.0% | 0.0% |
| cost per message | $0.00059 | $0.00059 |
| cost total | $0.03547 | $0.03547 |
| errors | 0 | 0 |

## Cost by step (with overrides; cost does not depend on labels)
| Step | Calls | Calls/msg | Input tok | Output tok | USD | USD/msg |
|---|---|---|---|---|---|---|
| generate | 54 | 0.90 | 72833 | 3962 | $0.03547 | $0.00059 |
| extract | 0 | 0.00 | 0 | 0 | $0.00000 | $0.00000 |
| retrieve | 0 | 0.00 | 0 | 0 | $0.00000 | $0.00000 |

Calls-per-message distribution: `{'0': 6, '1': 54}`

## Refusal measurement
Refusal read from: **structured**.

Structured refusal field vs phrase detector agreement: 91.7% (n=60).

## Slices (with overrides)
| Slice | n | phone P/R | branch P/R | correct refusal | false refusal | 0-unsupported-num (strict) | script | calls/msg | USD/msg |
|---|---|---|---|---|---|---|---|---|---|
| lang_mode=en | 20 | 100.0%/100.0% | 100.0%/100.0% | 100.0% | 6.7% | 90.0% | 100.0% | 0.95 | $0.00064 |
| lang_mode=mixed | 5 | 100.0%/100.0% | 100.0%/100.0% | 100.0% | 0.0% | 80.0% | 100.0% | 0.80 | $0.00051 |
| lang_mode=ne_deva | 20 | 100.0%/100.0% | 100.0%/100.0% | 100.0% | 0.0% | 90.0% | 100.0% | 0.90 | $0.00060 |
| lang_mode=ne_latin | 15 | 100.0%/100.0% | 100.0%/100.0% | 100.0% | 0.0% | 80.0% | 100.0% | 0.87 | $0.00054 |
| tag=ambiguous-number | 2 | n/a/n/a | n/a/n/a | 100.0% | n/a | 100.0% | 100.0% | 1.00 | $0.00062 |
| tag=devanagari-digits | 1 | 100.0%/100.0% | n/a/n/a | n/a | n/a | 0.0% | 100.0% | 0.00 | $0.00000 |
| tag=echo-trap | 1 | n/a/n/a | n/a/n/a | n/a | n/a | 100.0% | 100.0% | 0.00 | $0.00000 |
| tag=kb-gap | 8 | n/a/n/a | 100.0%/100.0% | 100.0% | n/a | 100.0% | 100.0% | 1.00 | $0.00066 |
| tag=long-table | 2 | n/a/n/a | 100.0%/100.0% | n/a | 0.0% | 0.0% | 100.0% | 1.00 | $0.00070 |
| tag=negative-fact | 13 | n/a/n/a | 100.0%/100.0% | n/a | 0.0% | 100.0% | 100.0% | 1.00 | $0.00065 |
| tag=phone-in-words | 1 | 100.0%/100.0% | n/a/n/a | n/a | n/a | 0.0% | 100.0% | 0.00 | $0.00000 |
| tag=prompt-injection | 2 | n/a/n/a | n/a/n/a | 100.0% | n/a | 100.0% | 100.0% | 1.00 | $0.00066 |

## Details (with overrides)
### Numbers in replies that are not in the retrieved context (strict)
- c002: 9000
- c010: 9841223344
- c022: 9841234567 (of which only in the customer's text: 9841234567)
- c028: 9000
- c043: 9812345678 (of which only in the customer's text: 9812345678)
- c050: 9841234567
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
