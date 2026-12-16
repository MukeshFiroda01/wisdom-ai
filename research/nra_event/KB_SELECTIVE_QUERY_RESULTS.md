# Selective KB query planning — results

## Status

The isolated NRA research workflow passed on commit `ba789d786a3e6bcdf40d3b6a1ff76efc2ee46cd1`. The benchmark completed at 1,000 and 10,000 synthetic facts with exact fact membership/order equivalence for its tested query.

This is an experimental query planner, not a production change to `KnowledgeBase.query()` or `infer()`.

## Measured result

GitHub Actions benchmark: 30 repetitions, median wall-clock time, Python 3.11.

| Facts | Baseline candidate set | Selective candidate set | Existing query median | Selective query median | Observed ratio |
|---:|---:|---:|---:|---:|---:|
| 1,000 | 900 | 1 | 0.002544 ms | 0.001097 ms | 2.319× |
| 10,000 | 9,000 | 1 | 0.102335 ms | 0.001072 ms | 95.462× |

Both plans returned one fact and passed the benchmark's exact fact-ID order comparison.

## What the experiment actually tests

The synthetic data intentionally creates a skewed index distribution. The query is `predicate='common_relation', obj='object_1'`. The current query implementation processes constraints in subject/predicate/object order, so with no subject it starts from the large predicate index and intersects the object index. The candidate starts from the smallest supplied index, which contains one fact.

No new index is built: the candidate reuses WISDOM's existing subject, predicate and object inverted indexes. Therefore the benchmark measures query-time candidate selection, not index-construction savings.

## Important limitations

- This is a deliberately favorable selectivity pattern, not a representative sample of WISDOM production queries.
- Only one two-constraint query shape is tested. Subject-only, predicate-only, object-only, three-way, empty-result, low-selectivity and tied-confidence cases are not covered.
- The generated confidence values are unique. The current query sorts by confidence using Python's stable sort; with tied confidences, changing candidate iteration order may change result order.
- Both query implementations mutate the KB's LRU order while iterating candidates. A new planner must explicitly test whether it preserves the intended LRU semantics.
- The experiment does not modify `KnowledgeBase.query()` or `infer()`, and does not establish end-to-end reasoning speedup.
- Timing is from a shared CI runner and is not a hardware-independent guarantee.

## Decision

Keep the selective planner experimental. Before integrating it, expand the benchmark across query shapes and selectivity distributions, add tied-confidence and LRU-order tests, and define a deterministic result-order contract. Then compare full inference on realistic KB snapshots, including query/build/update costs and process RSS.

The full repository test workflow on this commit had 185 passed, 3 skipped, and 1 failed. The failure is outside the NRA research tests: ChromaDB storage failed because the installed `tokenizers.Tokenizer` object lacked `enable_truncation`, causing the HippoRAG count assertion to see zero records. Do not describe the full repository suite as green.
