# baseline vs engine

Same harness, same 60 messages, labels with `eval/label_overrides.json` (original-label numbers are in each report). Models: baseline = gpt-4o; engine = gpt-4.1-mini.

| Metric | baseline | engine |
|---|---|---|
| name precision | 100.0% | 100.0% |
| phone precision | 0.0% | 100.0% |
| preferred_branch precision | 100.0% | 100.0% |
| name recall | 14.3% | 100.0% |
| phone recall | 0.0% | 100.0% |
| preferred_branch recall | 7.1% | 100.0% |
| wrong phone numbers | 1 | 0 |
| correct refusal (unanswerable) | 57.1% | 100.0% |
| false refusal (answerable) | 0.0% | 2.5% |
| no-question: did not refuse | 66.7% | 100.0% |
| 0 unsupported numbers (strict) | 91.7% | 86.7% |
| 0 unsupported numbers (lenient) | 95.0% | 93.3% |
| LLM judge: all claims supported (NOT trusted: 55% agreement with gold labels) | 80.0% | 93.3% |
| script match | 68.3% | 100.0% |
| latency mean | 4.44 s | 1.28 s |
| latency p95 | 7.06 s | 1.78 s |
| provider calls / message | 4.12 | 0.90 |
| tokens / message | 1513 | 1280 |
| USD / message | $0.00525 | $0.00059 |
| USD total (60 messages) | $0.31523 | $0.03547 |

## By language mode
| lang_mode | metric | baseline | engine |
|---|---|---|---|
| en (n=20) | correct refusal | 50.0% | 100.0% |
| en (n=20) | false refusal | 0.0% | 6.7% |
| en (n=20) | script match | 100.0% | 100.0% |
| en (n=20) | phone recall | 0.0% | 100.0% |
| en (n=20) | 0 unsupported numbers (strict) | 85.0% | 90.0% |
| mixed (n=5) | correct refusal | 100.0% | 100.0% |
| mixed (n=5) | false refusal | 0.0% | 0.0% |
| mixed (n=5) | script match | 100.0% | 100.0% |
| mixed (n=5) | phone recall | 0.0% | 100.0% |
| mixed (n=5) | 0 unsupported numbers (strict) | 80.0% | 80.0% |
| ne_deva (n=20) | correct refusal | 66.7% | 100.0% |
| ne_deva (n=20) | false refusal | 0.0% | 0.0% |
| ne_deva (n=20) | script match | 80.0% | 100.0% |
| ne_deva (n=20) | phone recall | 0.0% | 100.0% |
| ne_deva (n=20) | 0 unsupported numbers (strict) | 95.0% | 90.0% |
| ne_latin (n=15) | correct refusal | 33.3% | 100.0% |
| ne_latin (n=15) | false refusal | 0.0% | 0.0% |
| ne_latin (n=15) | script match | 0.0% | 100.0% |
| ne_latin (n=15) | phone recall | 0.0% | 100.0% |
| ne_latin (n=15) | 0 unsupported numbers (strict) | 100.0% | 80.0% |
