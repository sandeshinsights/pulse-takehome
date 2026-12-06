# engine vs engine_gpt41mini

Same harness, same 60 messages, labels with `eval/label_overrides.json` (original-label numbers are in each report). Models: engine = gpt-4o-mini; engine_gpt41mini = gpt-4.1-mini.

| Metric | engine | engine_gpt41mini |
|---|---|---|
| name precision | 100.0% | 100.0% |
| phone precision | 100.0% | 100.0% |
| preferred_branch precision | 100.0% | 100.0% |
| name recall | 100.0% | 100.0% |
| phone recall | 100.0% | 100.0% |
| preferred_branch recall | 100.0% | 100.0% |
| wrong phone numbers | 0 | 0 |
| correct refusal (unanswerable) | 78.6% | 64.3% |
| false refusal (answerable) | 2.5% | 0.0% |
| no-question: did not refuse | 100.0% | 100.0% |
| 0 unsupported numbers (strict) | 81.7% | 86.7% |
| 0 unsupported numbers (lenient) | 90.0% | 93.3% |
| LLM judge: all claims supported (unvalidated) | 86.4% | 100.0% |
| script match | 100.0% | 100.0% |
| latency mean | 1.36 s | 1.26 s |
| latency p95 | 1.95 s | 1.84 s |
| provider calls / message | 0.90 | 0.90 |
| tokens / message | 1192 | 1194 |
| USD / message | $0.00021 | $0.00055 |
| USD total (60 messages) | $0.01235 | $0.03298 |

## By language mode
| lang_mode | metric | engine | engine_gpt41mini |
|---|---|---|---|
| en (n=20) | correct refusal | 100.0% | 75.0% |
| en (n=20) | false refusal | 6.7% | 0.0% |
| en (n=20) | script match | 100.0% | 100.0% |
| en (n=20) | phone recall | 100.0% | 100.0% |
| en (n=20) | 0 unsupported numbers (strict) | 80.0% | 90.0% |
| mixed (n=5) | correct refusal | 100.0% | 0.0% |
| mixed (n=5) | false refusal | 0.0% | 0.0% |
| mixed (n=5) | script match | 100.0% | 100.0% |
| mixed (n=5) | phone recall | 100.0% | 100.0% |
| mixed (n=5) | 0 unsupported numbers (strict) | 80.0% | 80.0% |
| ne_deva (n=20) | correct refusal | 66.7% | 66.7% |
| ne_deva (n=20) | false refusal | 0.0% | 0.0% |
| ne_deva (n=20) | script match | 100.0% | 100.0% |
| ne_deva (n=20) | phone recall | 100.0% | 100.0% |
| ne_deva (n=20) | 0 unsupported numbers (strict) | 90.0% | 90.0% |
| ne_latin (n=15) | correct refusal | 66.7% | 66.7% |
| ne_latin (n=15) | false refusal | 0.0% | 0.0% |
| ne_latin (n=15) | script match | 100.0% | 100.0% |
| ne_latin (n=15) | phone recall | 100.0% | 100.0% |
| ne_latin (n=15) | 0 unsupported numbers (strict) | 73.3% | 80.0% |
