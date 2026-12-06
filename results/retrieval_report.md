# Retrieval report (rank_bm25 BM25Okapi, heading chunks, no provider calls)

Chunks indexed: 75. Labels: with overrides.

## no expansion
| slice | n | hit@1 | hit@3 | hit@5 | recall@1 | recall@3 | recall@5 |
|---|---|---|---|---|---|---|---|
| all | 40 | 60% | 72% | 72% | 45% | 57% | 59% |
| en | 15 | 80% | 100% | 100% | 69% | 88% | 90% |
| mixed | 3 | 67% | 67% | 67% | 33% | 33% | 50% |
| ne_deva | 12 | 33% | 42% | 42% | 17% | 21% | 21% |
| ne_latin | 10 | 60% | 70% | 70% | 45% | 60% | 60% |

Misses at k=5: c025 (ne_deva), c027 (ne_deva), c031 (ne_deva), c034 (ne_deva), c035 (ne_deva), c038 (ne_deva), c039 (ne_deva), c042 (ne_latin), c044 (ne_latin), c051 (ne_latin), c059 (mixed)

## with expansion
| slice | n | hit@1 | hit@3 | hit@5 | recall@1 | recall@3 | recall@5 |
|---|---|---|---|---|---|---|---|
| all | 40 | 90% | 98% | 100% | 68% | 80% | 88% |
| en | 15 | 100% | 100% | 100% | 86% | 88% | 90% |
| mixed | 3 | 100% | 100% | 100% | 67% | 67% | 83% |
| ne_deva | 12 | 83% | 92% | 100% | 58% | 75% | 88% |
| ne_latin | 10 | 80% | 100% | 100% | 55% | 80% | 85% |

Misses at k=5: none

## Top-1 BM25 score by kb_answerable (for the guardrail threshold)
| kb_answerable | n | min | median | max |
|---|---|---|---|---|
| False | 14 | 6.123 | 10.1495 | 27.936 |
| None | 6 | 3.388 | 4.5255 | 8.246 |
| True | 40 | 7.303 | 15.989 | 43.389 |
