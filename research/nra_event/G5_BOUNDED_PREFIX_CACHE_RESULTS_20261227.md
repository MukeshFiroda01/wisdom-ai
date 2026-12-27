# G5 bounded prefix-state reuse — confirmatory results

Date: 2026-12-27

## Protocol

- 30 independent seed clusters: 20261219–20261248.
- Four fixed synthesis depths: 2, 3, 4, 5; equal weight in the primary workload mix.
- Compare no prefix cache (limit 0) with a predeclared bounded prefix cache (64 entries).
- One generated task per seed/depth; seven timing repeats per policy/task.
- Both methods warmed; policy execution order randomized independently for each seed/depth/repeat.
- Median wall time per policy/task. Cache construction and version-space enumeration are both inside the timed call.
- Exact candidate set and operation-counter equality against the full-program reference enumerator is mandatory.
- Peak Python allocations measured separately with tracemalloc; not process RSS.

Workflow: [52121846714](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52121846714), both regression and confirmatory jobs succeeded.

Artifact ID: `17981486809`, ZIP SHA-256 `84e825a9c0bd4e9a9d5204be7b53280b9860dbab69cac0a38a57382b4728ab3c`.
JSON SHA-256: `95a31efa120801d53e58a0c53468aa02e3b42bfbaeeeba154c6005f04883b3b0`.

## Primary result

Equal-weight depth-mix mean wall-time saving: **31.56%**.
Seed-cluster bootstrap 95% CI: **31.09%–32.02%**.
The predeclared floor (mean ≥10%, lower 95% bound >5%) is met.
All rows had exact candidate and counter equivalence to the reference.

| Depth | Mean wall-time saving | Seed-bootstrap 95% CI | Mean peak Python allocation, no cache → 64-entry cache |
|---:|---:|---:|---:|
| 2 | 9.50% | 8.11–10.83% | 5.1 KB → 15.6 KB |
| 3 | 26.37% | 25.09–27.91% | 4.6 KB → 26.4 KB |
| 4 | 39.93% | 39.30–40.56% | 17.6 KB → 44.5 KB |
| 5 | 50.45% | 49.93–50.95% | 131.9 KB → 147.9 KB |

The depth-2 point estimate is below 10%; the equal-weight primary workload mix passes because depths 3–5 deliver larger savings. Memory increases, but measured peak Python allocation remains below 148 KB in all depth conditions. Native allocations and RSS were not measured.

## Decision

**G5 passes for the predeclared bounded version-space enumeration workload**: the end-to-end search call includes bounded cache construction and exact enumeration; 30 seed clusters support a 31.56% mean saving with lower 95% bound 31.09%, and exact candidate/counter equivalence was maintained.

This does not prove that every NRA pipeline or the active-query learner is cheaper. Upstream task generation, primitive discovery, library learning/maintenance, external oracle/network calls, process startup, and energy are outside this benchmark. The pass is explicitly scoped to the bounded version-space synthesis subroutine and its declared equal-weight depth mix. The earlier active-query G5 negative results remain valid and are not overwritten.
