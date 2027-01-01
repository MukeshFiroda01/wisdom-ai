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

## Current-head rerun — 2026-12-27 workflow run 52122577196

The later current-head confirmatory workflow produced artifact ID `17981908335`. Its raw artifact was downloaded and inspected because the earlier result section above records a different point estimate.

- ZIP SHA-256: `858ae8c4b576734e343950d853cb747e41848426d1db8945ae00f9f4acc1e162`.
- JSON SHA-256: `eae6397d16ba30ba0dd2786ac30ed2dad204afca7e07b4ce8db51453c98d93f8`.
- 30 independent seed clusters; depths 2–5; seven timing repeats; 64-entry cache; cache construction and enumeration inside the timed call; exact candidate/counter equivalence in every row.
- Equal-weight depth-mix mean wall-time saving: **26.9763%**; seed-cluster bootstrap 95% CI **26.4594%–27.4658%**.
- Depth-specific savings and 95% CIs: depth 2 **6.64%** [5.48%, 7.76%]; depth 3 **19.98%** [18.83%, 21.04%]; depth 4 **34.25%** [33.53%, 34.98%]; depth 5 **47.04%** [46.49%, 47.57%].
- Mean peak Python allocations increased with the cache at every depth: 5.05→15.58 KB, 4.57→26.37 KB, 17.60→44.53 KB, and 131.94→147.87 KB respectively. This remains tracemalloc-only, not process RSS or energy.

This current-head raw artifact supersedes the earlier 31.56% point estimate for the current PR head; the two workflow artifacts are retained separately and must not be averaged. Both results meet the frozen threshold for this bounded version-space enumeration workload, but neither expands the claim to upstream primitive discovery/library learning, external oracle/network cost, process startup, or the full NRA lifecycle.


## Current-head rerun — 2026-12-31 workflow run 52975414775

The latest PR-head rerun completed successfully on commit `db220530b77305dd83bf47e5a3aff3d9b4c2a047`. Both the `regression` and `confirmatory` jobs succeeded.

- Artifact ID: `18352023219`.
- Artifact ZIP SHA-256: `fb4c31ff61c872fa70f64bff2532262b029b8316c15424a062f4416d259a036d`.
- JSON SHA-256: `1b4e2aa3e4cfde234c2c05f62c070738bd64b809cfba8f30c7bd8437cc2eba1f`.
- 30 independent seed clusters, depths 2–5, seven timing repeats, bounded cache limit 64; cache construction and enumeration are included in the timed call.
- Equal-weight depth-mix mean wall-time saving: **26.1127%**; seed-cluster bootstrap 95% CI **25.3625%–26.7619%**.
- Exact candidate and operation-counter equivalence held in all 120 seed-depth rows.
- Depth-specific mean savings: depth 2 **4.9701%** [2.2699%, 7.1767%]; depth 3 **19.0793%** [17.7707%, 20.2232%]; depth 4 **33.6352%** [32.9351%, 34.3342%]; depth 5 **46.7661%** [46.1421%, 47.3728%].
- Mean peak Python allocations increase under caching at every depth: 5.05→15.58 KB, 4.57→26.37 KB, 17.60→44.53 KB, and 131.94→147.87 KB. This remains tracemalloc-only, not process RSS or energy.

This artifact supersedes both earlier point estimates for the current PR head. The bounded-workload acceptance floor remains met. Note the depth-2 result is now particularly weak (4.97%, with lower CI 2.27%); it is not a per-depth pass. The equal-weight mixture still passes the predeclared workload criterion. No conclusion about full NRA pipeline efficiency follows.
