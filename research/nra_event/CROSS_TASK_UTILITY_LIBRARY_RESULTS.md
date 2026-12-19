# Cross-task utility library — first 30-seed result

**Workflow:** [GitHub Actions run 50459345522](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50459345522)  
**Benchmark artifact:** `cross-task-utility-library`, artifact ID `17298511212`  
**Benchmark revision:** `b77d356a1b6638ee9e80e67f1d2a8f2de72534f5`  
**Seeds:** 20261247–20261276 (30)  
**Scope:** synthetic known nine-operator DSL; 12 training tasks and six held-out motif/tail compositions per seed.

## Predeclared objective

Enumerate exact-fit candidate programs for the 12 training tasks. Candidate two-operator phrases must occur in at least three distinct training-task candidate sets. Starting from an empty library, greedily add a macro only when it increases the number of distinct training tasks exactly synthesizable at vocabulary depth two. Held-out compositions are excluded from candidate discovery, phrase selection, and utility scoring.

This is a training-task utility objective, not an optimization against the held-out result.

## Held-out results

| Method | Exact compositions | Exact rate | Solved compositions | Mean candidate evaluations / held-out task |
|---|---:|---:|---:|---:|
| Direct depth 3 | 160/180 | 88.89% | 180/180 | 267.27 |
| Direct depth 2 | 30/180 | 16.67% | 32/180 | 83.72 |
| Cross-task utility library, depth 2 | **173/180** | **96.11%** | 176/180 | 104.31 |

The cross-task library improved exact held-out results over direct depth-3 synthesis by 13 compositions (7.22 percentage points). Across 30 paired seeds, the mean improvement was 0.433 compositions per six-task seed; paired Student-t 95% CI: **[0.084, 0.783] compositions per seed**, equivalent to **[1.40, 13.04] percentage points**. It was better in 14 seeds, tied in 14, and worse in 2.

The pooled Wilson 95% interval for 173/180 is approximately **92.19%–98.10%**. The 180 evaluations are six fixed held-out composition structures repeated across 30 independently seeded I/O draws; they are not 180 independent task-generator families.

## Training utility and cost boundaries

- Mean number of training tasks exactly synthesizable at depth two increased from **5.13/12** to **12/12**.
- The selector retained **3 macros per seed** on average (exactly three in this run).
- Mean macro-selection wall time: **62.34 ms/seed**.
- Candidate discovery examined **9,828 candidate programs/seed** across the 12 training tasks (the 9 + 81 + 729 bounded grammar enumeration per task).
- Held-out candidate evaluations fell from **267.27/task** for direct depth three to **104.31/task** for the library method, a **60.97% reduction** in that held-out search counter.

The candidate-evaluation reduction is not an end-to-end cost reduction. The library method pays training candidate discovery and macro-selection costs; the selection utility evaluations are included in the 62.34 ms selection time but are not separately counted as candidate evaluations. Direct and library end-to-end wall time, process RSS, energy, persistent storage, and maintenance/retraining costs were not jointly compared. Do not use this result to claim G5.

## Interpretation

This is the first result in this series where the learned library outperformed the direct depth-3 baseline on held-out exact composition, rather than only reducing representation length or beating a depth-2 control. The result is promising but narrow:

1. All tasks use the same known nine-operator DSL and the same synthetic motif/tail generator.
2. The held-out set has six composition structures per seed, not 200 independent task structures.
3. The 30 seeds vary input/output demonstrations, not the underlying domain or grammar.
4. The selector is greedy and uses exact training-task solvability at depth two; alternative utility objectives and stronger synthesis baselines remain untested.
5. The 7.22-point paired improvement is statistically positive across these seeds, but does not establish cross-domain transfer, open-ended primitive discovery, or a general architecture advantage.

**Gate decision:** no new acceptance gate is passed by this experiment. G2 still requires ≥95% on 200 genuinely unseen tasks under its full protocol. G3's existing bounded known-DSL pass remains unchanged; this experiment is supplementary evidence, not a replacement for the predeclared 200-composition gate. G4, G5, G6, and G7 remain unpassed.

## Next falsification test

Freeze the selector and test it on a new task generator / grammar family, with at least 200 independently defined held-out compositions and direct depth-3 plus established synthesis baselines. Keep the existing test suite untouched. Report task-level outcomes, per-seed paired intervals, discovery and selection costs, runtime, memory, and failure/abstention rates.


## December 19 — repeated full-lifecycle timing audit

**Workflow:** [50484284429](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50484284429)  
**Artifact:** `cross-task-utility-library`, ID `17308905079`  
**Benchmark revision:** `5cf09d130de640ec93f426091f25d70c2096d2ae`

The timing protocol was strengthened to one excluded warm-up and seven measured repetitions per method and held-out task. Method order is rotated by seed and repetition. The reported task timings are medians of the seven repeats; correctness and candidate counts are collected separately. The full workflow completed successfully.

| Metric | Mean |
|---|---:|
| Library discovery wall time | 20.51 ms/seed |
| Greedy selection wall time, including baseline utility | 63.91 ms/seed |
| Total library build wall time | **84.41 ms/seed** |
| Direct depth-3 execution | **0.5013 ms/task** |
| Library execution | **0.3148 ms/task** |
| Per-task execution saving | **0.1865 ms/task (37.2%)** |
| Serialized macro-library JSON | 104 bytes/seed |

Paired 95% Student-t CI for the per-task wall-time saving: **0.1407–0.2323 ms/task**. Arithmetic amortization, using the mean build cost and mean per-task times:

| Reuse count | Direct depth-3 cost | Library build + execution | Library saving |
|---:|---:|---:|---:|
| 1 | 0.501 ms | 84.729 ms | −16,802.5% |
| 10 | 5.013 ms | 87.561 ms | −1,646.8% |
| 100 | 50.128 ms | 115.890 ms | −131.2% |
| 1,000 | 501.279 ms | 399.173 ms | **+20.4%** |

Mean break-even is approximately **453 reused tasks**. At 1,000 reuses, paired per-seed savings average **14.8%**, 95% CI **6.0%–23.6%**; 22/30 seeds favour the library. At 1, 10, and 100 reuses, all 30 per-seed comparisons favour direct depth-3. These are synthetic benchmark amortization estimates, not production cost claims.

**G5 decision: NOT PASSED.** The 1,000-reuse timing interval clears the numerical 10% point-estimate target and 5% lower-bound target in this narrow workload, but the full gate also requires matched end-to-end accounting for conversion/compilation, process RSS, energy, persistent storage, maintenance/retraining, and representative workloads. This benchmark measures wall/CPU execution and serialized macro JSON only. The 104-byte value is not total system storage. No energy or process-RSS claim is made.

The previous one-shot timing estimate is superseded by this repeated timing result. Accuracy remains 173/180 (96.11%) versus 160/180 (88.89%) direct depth-3, within the same narrow known-DSL task family. The six held-out composition structures are still repeated across seeds, not 180 independent task-generator families.
