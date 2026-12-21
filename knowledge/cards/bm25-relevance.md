# How does BM25 rank search results?

## Why does a rare term often outrank a repeated common word?

In Locus, BM25 gives a term more weight when fewer candidate documents contain it (inverse document frequency). Repeating the term adds progressively less. Length normalization reduces the advantage of long documents.

For example, among many notes mentioning storage, a query for storage latency can favor a short note containing latency over a long list repeating storage, if latency is rare.

Scores depend on the candidate set and field weights. They measure lexical relevance, not correctness or confidence. Changing the search scope can change the ranking.

Source: [Locus search implementation](../../scripts/search-kb.py), function `_bm25_rank`.
