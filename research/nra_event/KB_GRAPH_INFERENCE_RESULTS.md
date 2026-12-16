# WISDOM KB graph inference: adjacency-cache experiment

## Scope

This experiment compares the current KnowledgeBase.infer() breadth-first
traversal, which calls the indexed KnowledgeBase.query() at each visited
node, with a read-only adjacency view built once from those same query
results. It is deliberately isolated: neither production method is changed.

The synthetic graph uses one transitive predicate (is_a), bounded-degree
directed edges, confidence-weighted traversal, cycle protection, four-hop
maximum depth, and the same derived-result/path logic as the existing method.
The candidate adjacency lists are populated using KnowledgeBase.query() so
their per-node fact order and confidence filtering match the baseline.

## Required interpretation

The benchmark reports adjacency build time separately, baseline and cached
query-batch time, build-plus-query total, steady-state and build-amortized
ratios, fact references retained by the cache, and exact output equivalence
before timing.

This is a cache/amortization experiment, not a new reasoning algorithm.
It may trade memory for lower repeated-query latency. The retained fact
references are not process RSS and do not account for Python container
overhead. No energy, RSS, persistence, concurrent-update, or graph-mutation
measurements are claimed.

## Decision gate

Do not integrate the adjacency view into WISDOM unless exact output and path
equivalence holds across cycles, ties, missing nodes, confidence thresholds,
and graph updates; repeated-query gains exceed adjacency construction cost at
realistic query frequencies; memory overhead is measured with process
RSS/tracemalloc and compared with the existing three inverted indexes; cache
invalidation/update costs are included; and the benchmark is rerun on a
representative exported WISDOM graph, not only synthetic ring-like graphs.

A cache that wins only after many repeated queries may still be useful for
stable, frequently traversed subgraphs, but it is not a universal replacement
for indexed traversal.


## LRU semantic boundary

The existing `KnowledgeBase.query()` updates LRU order while iterating a
set of candidate fact IDs. The order is therefore tied to that query's
candidate enumeration. A prebuilt adjacency list has a different ordering,
and faithfully recreating the original LRU touch sequence would require
re-running the indexed candidate query, removing the main traversal saving.

Accordingly, this prototype measures inferred-output equivalence and prevents
stale cached references from resurrecting evicted facts, but it does **not**
claim LRU-order equivalence or drop-in behavioural equivalence. The cache
must not be integrated into production `infer()` as-is. Any future integration
would need an explicit LRU policy decision (or a redesigned deterministic
access policy) and separate correctness/performance evaluation.
