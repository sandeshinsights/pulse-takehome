# Retrieval report (BM25, heading chunks, no provider calls)

Chunks indexed: 75. Labels: with overrides.

## no expansion
| slice | n | hit@1 | hit@3 | hit@5 | doc-recall@5 |
|---|---|---|---|---|---|
| all | 40 | 57% | 65% | 72% | 58% |
| en | 15 | 73% | 87% | 100% | 88% |
| mixed | 3 | 67% | 67% | 67% | 50% |
| ne_deva | 12 | 33% | 42% | 42% | 21% |
| ne_latin | 10 | 60% | 60% | 70% | 60% |

Misses at k=5: c025 (ne_deva), c027 (ne_deva), c031 (ne_deva), c034 (ne_deva), c035 (ne_deva), c038 (ne_deva), c039 (ne_deva), c042 (ne_latin), c044 (ne_latin), c051 (ne_latin), c059 (mixed)

## with expansion
| slice | n | hit@1 | hit@3 | hit@5 | doc-recall@5 |
|---|---|---|---|---|---|
| all | 40 | 90% | 100% | 100% | 85% |
| en | 15 | 100% | 100% | 100% | 88% |
| mixed | 3 | 100% | 100% | 100% | 67% |
| ne_deva | 12 | 83% | 100% | 100% | 88% |
| ne_latin | 10 | 80% | 100% | 100% | 85% |

Misses at k=5: none

## Top-1 BM25 score by kb_answerable (for the guardrail threshold)
| kb_answerable | n | min | median | max |
|---|---|---|---|---|
| False | 14 | 6.28 | 11.5195 | 28.079 |
| None | 6 | 3.441 | 4.6905 | 8.328 |
| True | 40 | 7.597 | 17.0295 | 46.771 |
