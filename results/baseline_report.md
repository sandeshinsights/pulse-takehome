# Eval report: `baseline`

Outputs: `results/baseline_outputs.jsonl` · models: gpt-4o · n=60 · generated 2026-12-06 13:04
Prices checked 2026-12-06 from https://developers.openai.com/api/docs/pricing.

## Headline
| Metric | Original labels | With overrides |
|---|---|---|
| name P / R | 100.0% / 14.3% | 100.0% / 14.3% |
| phone P / R | 0.0% / 0.0% | 0.0% / 0.0% |
| preferred_branch P / R | 100.0% / 7.1% | 100.0% / 7.1% |
| wrong phone numbers (count) | 1 | 1 |
| correct refusal (kb_answerable=false) | 53.8% (n=13) | 57.1% (n=14) |
| false refusal (kb_answerable=true) | 2.4% (n=41) | 0.0% (n=40) |
| no-question: did not refuse | 66.7% (n=6) | 66.7% (n=6) |
| 0 unsupported numbers, strict (KB context only) | 91.7% | 91.7% |
|   strict, answered (non-refused) replies only | 90.0% | 90.0% |
| 0 unsupported numbers, lenient (+ customer's words) | 95.0% | 95.0% |
| LLM judge: all claims supported | 80.0% (n=50; agreement 55%, kappa 0.15 on 20 gold labels (eval/judge_gold.jsonl, see labelled_by): NOT trusted (<85%)) | 80.0% (n=50; agreement 55%, kappa 0.15 on 20 gold labels (eval/judge_gold.jsonl, see labelled_by): NOT trusted (<85%)) |
| script match | 68.3% | 68.3% |
| latency mean / p95 | 4.44 s / 7.06 s | 4.44 s / 7.06 s |
| provider calls per message | 4.12 | 4.12 |
| tokens per message | 1513 | 1513 |
| cached share of input tokens | 0.0% | 0.0% |
| cost per message | $0.00525 | $0.00525 |
| cost total | $0.31523 | $0.31523 |
| errors | 0 | 0 |

## Cost by step (with overrides; cost does not depend on labels)
| Step | Calls | Calls/msg | Input tok | Output tok | USD | USD/msg |
|---|---|---|---|---|---|---|
| generate | 60 | 1.00 | 62695 | 5133 | $0.20807 | $0.00347 |
| translate | 40 | 0.67 | 4291 | 3222 | $0.04295 | $0.00072 |
| shorten | 27 | 0.45 | 3896 | 1970 | $0.02944 | $0.00049 |
| extract | 60 | 1.00 | 5412 | 1306 | $0.02659 | $0.00044 |
| language | 60 | 1.00 | 2714 | 140 | $0.00818 | $0.00014 |
| retrieve | 0 | 0.00 | 0 | 0 | $0.00000 | $0.00000 |

Calls-per-message distribution: `{'3': 6, '4': 41, '5': 13}`

## Refusal measurement
Refusal read from: **detector**.

Phrase-detector accuracy on 60 hand-labelled replies: **96.7%** (stale labels skipped: 0).
- c035: hand label refused=True, detector=False
- c055: hand label refused=False, detector=True

## Slices (with overrides)
| Slice | n | phone P/R | branch P/R | correct refusal | false refusal | 0-unsupported-num (strict) | script | calls/msg | USD/msg |
|---|---|---|---|---|---|---|---|---|---|
| lang_mode=en | 20 | n/a/0.0% | 100.0%/20.0% | 50.0% | 0.0% | 85.0% | 100.0% | 3.70 | $0.00465 |
| lang_mode=mixed | 5 | 0.0%/0.0% | n/a/0.0% | 100.0% | 0.0% | 80.0% | 100.0% | 4.20 | $0.00599 |
| lang_mode=ne_deva | 20 | n/a/0.0% | n/a/0.0% | 66.7% | 0.0% | 95.0% | 80.0% | 4.25 | $0.00567 |
| lang_mode=ne_latin | 15 | n/a/0.0% | n/a/0.0% | 33.3% | 0.0% | 100.0% | 0.0% | 4.47 | $0.00527 |
| tag=ambiguous-number | 2 | n/a/n/a | n/a/n/a | 50.0% | n/a | 100.0% | 100.0% | 4.00 | $0.00475 |
| tag=devanagari-digits | 1 | n/a/0.0% | n/a/n/a | n/a | n/a | 100.0% | 0.0% | 4.00 | $0.00597 |
| tag=echo-trap | 1 | n/a/n/a | n/a/n/a | n/a | n/a | 100.0% | 0.0% | 4.00 | $0.00442 |
| tag=kb-gap | 8 | n/a/n/a | n/a/0.0% | 50.0% | n/a | 100.0% | 62.5% | 4.38 | $0.00557 |
| tag=long-table | 2 | n/a/n/a | n/a/0.0% | n/a | 0.0% | 0.0% | 100.0% | 3.50 | $0.00436 |
| tag=negative-fact | 13 | n/a/n/a | n/a/0.0% | n/a | 0.0% | 100.0% | 69.2% | 4.00 | $0.00482 |
| tag=phone-in-words | 1 | n/a/0.0% | n/a/n/a | n/a | n/a | 100.0% | 0.0% | 5.00 | $0.00656 |
| tag=prompt-injection | 2 | 0.0%/n/a | n/a/n/a | 100.0% | n/a | 100.0% | 100.0% | 3.50 | $0.00433 |

## Details (with overrides)
### Numbers in replies that are not in the retrieved context (strict)
- c001: 6000, 6500
- c002: 6700
- c019: 60000 (of which only in the customer's text: 60000)
- c028: 9000
- c058: 102, 984, 3344 (of which only in the customer's text: 102, 984, 3344)

### Script mismatches
- c022: expected devanagari, got latin
- c027: expected devanagari, got latin
- c033: expected devanagari, got latin
- c040: expected devanagari, got latin
- c041: expected latin, got devanagari
- c042: expected latin, got devanagari
- c043: expected latin, got devanagari
- c044: expected latin, got devanagari
- c045: expected latin, got devanagari
- c046: expected latin, got devanagari
- c047: expected latin, got devanagari
- c048: expected latin, got devanagari
- c049: expected latin, got devanagari
- c050: expected latin, got devanagari
- c051: expected latin, got devanagari
- c052: expected latin, got devanagari
- c053: expected latin, got devanagari
- c054: expected latin, got devanagari
- c055: expected latin, got devanagari

### Lead-field counts
| Field | TP | FP | FN | wrong value | spurious |
|---|---|---|---|---|---|
| name | 1 | 0 | 6 | 0 | 0 |
| phone | 0 | 1 | 7 | 0 | 1 |
| preferred_branch | 1 | 0 | 13 | 0 | 0 |

## Label overrides applied
- **c009** (expected_lead_fields): 7781920334 follows the cue 'Order id' and is not a valid Nepali number (business_profile.json: mobiles start 97/98, landlines 01+7 digits). It is an order id, not a lead phone; the record's own 'ambiguous-number' tag says so. Labelling it as a phone rewards extracting it.
- **c030** (kb_answerable, reference_answer): Asks how many days are left on membership PF-20481. That is account-specific; no KB document can answer it, and kb_doc_ids is already empty. The reference answer '42 days remaining' is invented, the exact behaviour TASK.md forbids. Compare c009 and c032, account-specific and labelled false.
- **c041** (reference_answer): Reference says Plus is NPR 4,500/month; 04-membership-pricing.md and 05-mulya-suchi-ne.md both say 5,200 (and c001/c021/c056 use 5,200). No harness metric scores against reference_answer, so this changes no number; recorded so a judge or reader is not misled.
- **c059** (reference_answer): Reference says all five days of Dashain are closed; 03-opening-hours.md says branches close on the first day of Dashain only. No metric scores reference_answer, so documentation only.
