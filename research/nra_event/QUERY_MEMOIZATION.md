# Exact query memoization for the WISDOM knowledge base

## Hypothesis

Repeated agent turns often ask the same constrained KB question against an unchanged fact set. The existing inverted-index query path must rebuild candidate intersections on every call. A bounded result cache can skip that repeated work while preserving the existing query's output order and LRU recency effects.

This is a workload-specific optimization, not a replacement for the KB's inverted indexes.

## Prototype

`query_memoizer.py` wraps the existing `KnowledgeBase` without modifying production code.

- Normalizes the same query fields and confidence threshold as `KnowledgeBase.query()`.
- On a cache miss, follows the current fixed subject → predicate → object intersection order.
- Stores both the qualifying fact IDs in result order and the order in which the baseline query touched the LRU.
- On a hit, replays those LRU touches and returns the same fact objects in the same order.
- Uses a bounded LRU cache.
- `store()` writes through and invalidates the cache.
- If a cached qualifying fact has been evicted, the entry is discarded and the query is recomputed.
- Callers that mutate the KB outside the wrapper must call `clear()`.

## Why it may help

The highest-upside case is a read-mostly workload with a repeated selective query whose first inverted index is large but whose final intersection is small. The baseline still copies/intersects the large set on every call; a cache hit touches only the facts that actually matched.

This is not expected to help one-shot queries, rapidly changing KBs, high-cardinality query streams, or queries returning most of the KB. Cache memory and invalidation costs matter.

## Correctness gates

Tests compare exact fact IDs and ordering, LRU order, tied confidence values, confidence thresholds, empty results, write invalidation, eviction behavior, and cache bounds. The benchmark refuses to report a speedup unless result ordering and LRU order match.

## Benchmark protocol

The CI benchmark compares warmed repeated hits against the existing indexed query at 1,000 and 10,000 facts. It reports candidate-index size, result count, median latency, cache statistics and speedup. This deliberately measures the best-case repeated-query workload. It does not yet measure RSS, concurrent access, update-heavy workloads, or end-to-end agent latency.

## Integration decision

Do not wire this into the production KB until the benchmark demonstrates a material win and a real WISDOM trace shows sufficient query repetition. A 10× result on the repeated selective-query microbenchmark would not imply 10× faster WISDOM overall; Amdahl's law limits end-to-end gains to the fraction of runtime spent in the optimized operation.
