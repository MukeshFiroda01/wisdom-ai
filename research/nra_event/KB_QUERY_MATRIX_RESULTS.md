# KB query planner matrix — CI results

## Status

The expanded query-shape benchmark and its tests passed in GitHub Actions on commit `634d90357e512cc223c7eb01b90aea4089da2050`. The isolated NRA workflow completed successfully, including all existing research benchmarks and the new matrix.

## Measurements

Python 3.11, shared GitHub Actions runner, 20 repetitions, median wall-clock time. All cases preserved exact fact membership and result order.

### 10,000 facts

| Query shape | Results | Existing query (ms) | Smallest-index planner (ms) | Ratio: existing / candidate |
|---|---:|---:|---:|---:|
| Subject only | 10 | 0.003265 | 0.003530 | 0.93× |
| Common predicate only | 9,000 | 3.880966 | 3.950514 | 0.98× |
| Rare predicate only | 1,000 | 0.276626 | 0.289019 | 0.96× |
| Object only | 1 | 0.001317 | 0.001658 | 0.79× |
| Subject + predicate | 10 | 0.003906 | 0.004171 | 0.94× |
| Subject + object | 1 | 0.001703 | 0.002123 | 0.80× |
| Predicate + object | 1 | 0.100312 | 0.002093 | 47.93× |
| Three-way | 1 | 0.002178 | 0.002329 | 0.94× |
| Empty intersection | 0 | 0.001747 | 0.002153 | 0.81× |
| Missing key | 0 | 0.001407 | 0.001822 | 0.77× |

### 1,000 facts

The same pattern appeared at smaller scale: predicate + object was 2.96× faster, while the other nine query shapes ranged from 0.70× to 1.07×. The candidate was slower in eight of the nine non-target cases.

## Interpretation

The selective planner is a specialized optimization, not a generally superior replacement. It helps when the existing fixed order begins from a large index and another supplied constraint has a dramatically smaller index. It adds overhead when the first index is already small, when only one index is supplied, or when most candidates must be returned.

The best follow-up is a guarded planner: retain the existing fixed order by default and only reorder when the first index is sufficiently large and another index is substantially smaller. Before any production integration, it must preserve tied-confidence ordering and LRU side effects exactly, and be benchmarked against a representative query workload.

## Boundaries

- Synthetic, deliberately skewed index distributions; not a production KB workload.
- No end-to-end inference benchmark, index-build comparison, RSS measurement, or energy measurement.
- Wall-clock values are specific to this CI runner.
- The selective planner remains research-only; production `KnowledgeBase.query()` is unchanged.
