# Behavior-Normalized Version-Space: Multi-Seed Results

**Status:** exploratory result; not an NRA acceptance-gate pass  
**Optimized implementation commit:** `9edef32b0bd154e6683769f11616c2a3c3dfa3fc`  
**Initial optimized workflow run:** `50360837440` (completed successfully)  
**Extended depth-2–5 workflow run:** `50364335670` (completed successfully)  
**Latest artifact:** `nra-version-space-multiseed-compositions` (77 JSON files; artifact ID `17258776147`)  
**Seeds:** 20261218–20261227

## Design

Four bounded-DSL synthesis/query policies are compared: `active`, `fixed`, `behavior_uniform`, and `mdl_behavior`. The benchmark uses a known nine-operator library, deterministic synthetic targets, disjoint training/query/signature-probe/held-out input pools, and held-out exact program validation.

- Composition controls: 10 seeds × 30 tasks at target depths 2 and 3 (300 tasks per depth), plus 10 seeds × 20 tasks at target depths 4 and 5 (200 tasks per depth); 4 training examples, 40 query inputs, 16 independent signature probes, and 100 held-out examples per task.
- Redundant-grammar controls: 10 seeds × 10 tasks at each of 0, 3, and 9 duplicate callable aliases (100 tasks per alias condition); target depth 2, 4 training examples, 25 query inputs, 16 probes, and 50 held-out examples per task.
- Confidence intervals: two-sided 95% Student-t intervals over ten seed-level means. Tasks are nested within seeds.

These are synthetic, known-DSL experiments. They do not establish open-ended primitive invention, cross-domain transfer, noisy-data robustness, or real-world performance.

## Composition results after query-output reuse optimization

Values are means per task; brackets are 95% seed-level confidence intervals.

### Target depth 2 (300 tasks)

| Policy | Oracle queries | Held-out exact-task rate | Program evaluations | End-to-end wall ms |
|---|---:|---:|---:|---:|
| Active | 0.303 [0.254, 0.353] | 1.000 [1.000, 1.000] | 1,606.0 [1,515.6, 1,696.3] | 2.590 [2.457, 2.723] |
| Fixed | 0.353 [0.285, 0.422] | 1.000 [1.000, 1.000] | 1,631.5 [1,540.4, 1,722.5] | 2.591 [2.460, 2.721] |
| Behavior-uniform | 0.310 [0.254, 0.366] | 1.000 [1.000, 1.000] | 1,790.7 [1,680.8, 1,900.6] | 2.890 [2.726, 3.054] |
| MDL behavior | 0.303 [0.254, 0.353] | 1.000 [1.000, 1.000] | 1,785.5 [1,678.1, 1,892.9] | 2.910 [2.748, 3.072] |

### Target depth 3 (300 tasks)

| Policy | Oracle queries | Held-out exact-task rate | Program evaluations | End-to-end wall ms |
|---|---:|---:|---:|---:|
| Active | 0.210 [0.154, 0.266] | 1.000 [1.000, 1.000] | 1,713.0 [1,596.6, 1,829.5] | 2.846 [2.683, 3.009] |
| Fixed | 0.247 [0.165, 0.328] | 1.000 [1.000, 1.000] | 1,741.9 [1,595.7, 1,888.2] | 2.874 [2.667, 3.080] |
| Behavior-uniform | 0.210 [0.154, 0.266] | 1.000 [1.000, 1.000] | 1,903.1 [1,756.4, 2,049.7] | 3.137 [2.921, 3.353] |
| MDL behavior | 0.203 [0.156, 0.250] | 1.000 [1.000, 1.000] | 1,899.8 [1,758.4, 2,041.1] | 3.146 [2.930, 3.361] |

### Paired seed-level differences versus fixed

Differences are policy minus fixed; brackets are 95% paired Student-t intervals over the ten seed-level differences.

| Depth | Policy | Oracle queries/task | Wall ms/task | Program evaluations/task |
|---|---|---:|---:|---:|
| 2 | Active | -0.050 [-0.078, -0.022] | -0.001 [-0.029, +0.027] | -25.5 [-45.8, -5.2] |
| 2 | Behavior-uniform | -0.043 [-0.073, -0.013] | +0.300 [+0.223, +0.376] | +159.2 [+130.3, +188.2] |
| 2 | MDL behavior | -0.050 [-0.078, -0.022] | +0.319 [+0.273, +0.366] | +154.1 [+129.6, +178.5] |
| 3 | Active | -0.037 [-0.073, -0.0003] | -0.027 [-0.078, +0.024] | -28.9 [-66.1, +8.3] |
| 3 | Behavior-uniform | -0.037 [-0.073, -0.0003] | +0.264 [+0.229, +0.298] | +161.1 [+139.2, +183.1] |
| 3 | MDL behavior | -0.043 [-0.094, +0.007] | +0.272 [+0.231, +0.313] | +157.8 [+131.5, +184.1] |

The optimized active policy reduces oracle queries and has lower mean candidate-evaluation counts than fixed selection at both depths. The paired evaluation-count interval excludes zero at depth 2, but includes zero at depth 3. Wall-time intervals include zero at both depths: this benchmark does not establish a runtime speedup or penalty for active versus fixed selection. Behavior-uniform and MDL behavior remain materially more expensive than fixed in both candidate evaluations and measured wall time, without higher held-out exact-task accuracy.

## Redundant-grammar control (optimized implementation)

All policies retained 100/100 held-out exact tasks and resolved 100/100 tasks on the finite query pool in each alias condition.

| Duplicate aliases | Policy | Oracle queries/task | Program evaluations/task | Wall ms/task |
|---:|---|---:|---:|---:|
| 0 | Active | 0.090 | 202.74 | 0.366 |
| 0 | Fixed | 0.100 | 203.23 | 0.356 |
| 0 | Behavior-uniform | 0.090 | 238.42 | 0.401 |
| 0 | MDL behavior | 0.090 | 238.42 | 0.411 |
| 3 | Active | 0.090 | 375.17 | 0.548 |
| 3 | Fixed | 0.100 | 376.15 | 0.537 |
| 3 | Behavior-uniform | 0.090 | 444.45 | 0.610 |
| 3 | MDL behavior | 0.090 | 444.45 | 0.607 |
| 9 | Active | 0.090 | 771.76 | 0.988 |
| 9 | Fixed | 0.100 | 773.72 | 0.959 |
| 9 | Behavior-uniform | 0.090 | 907.44 | 1.126 |
| 9 | MDL behavior | 0.090 | 907.44 | 1.113 |

Duplicate aliases substantially increase work for every policy. Behavior-class normalization did not neutralize this grammar-size cost. This result is limited to exact duplicate callables and the tested finite signatures.


## Extended composition results: depths 4 and 5

The extended workflow completed successfully on 10 seeds. Each depth has 200 tasks, 4 training examples, 40 query inputs, 16 independent signature probes, and 100 held-out examples per task. Every policy resolved all 200 tasks on the finite query pool and achieved 200/200 held-out exact tasks at both depths.

Values are means per task; brackets are 95% Student-t intervals across ten seed-level means.

### Target depth 4 (200 tasks)

| Policy | Oracle queries | Held-out exact-task rate | Program evaluations | End-to-end wall ms |
|---|---:|---:|---:|---:|
| Active | 0.425 [0.340, 0.510] | 1.000 [1.000, 1.000] | 219,945.9 [170,888.8, 269,003.1] | 466.330 [365.711, 566.949] |
| Fixed | 0.590 [0.471, 0.709] | 1.000 [1.000, 1.000] | 221,560.7 [172,543.3, 270,578.1] | 468.692 [368.068, 569.315] |
| Behavior-uniform | 0.450 [0.369, 0.531] | 1.000 [1.000, 1.000] | 250,506.0 [191,995.0, 309,016.9] | 531.745 [411.134, 652.355] |
| MDL behavior | 0.425 [0.340, 0.510] | 1.000 [1.000, 1.000] | 250,214.2 [191,687.0, 308,741.3] | 532.852 [411.907, 653.796] |

### Target depth 5 (200 tasks)

| Policy | Oracle queries | Held-out exact-task rate | Program evaluations | End-to-end wall ms |
|---|---:|---:|---:|---:|
| Active | 0.490 [0.398, 0.582] | 1.000 [1.000, 1.000] | 290,216.1 [224,787.5, 355,644.7] | 607.785 [477.076, 738.494] |
| Fixed | 0.685 [0.554, 0.816] | 1.000 [1.000, 1.000] | 292,795.0 [227,417.3, 358,172.7] | 611.655 [481.364, 741.947] |
| Behavior-uniform | 0.495 [0.405, 0.585] | 1.000 [1.000, 1.000] | 334,272.4 [256,519.3, 412,025.6] | 700.818 [544.666, 856.971] |
| MDL behavior | 0.490 [0.398, 0.582] | 1.000 [1.000, 1.000] | 333,953.6 [256,105.9, 411,801.3] | 701.527 [545.303, 857.750] |

### Paired differences versus fixed order at depths 4–5

Differences are policy minus fixed; intervals are 95% paired Student-t intervals over the ten seed-level differences.

| Depth | Policy | Oracle queries/task | Wall ms/task | Program evaluations/task |
|---|---|---:|---:|---:|
| 4 | Active | -0.165 [-0.230, -0.100] | -2.362 [-3.889, -0.835] | -1,614.8 [-2,238.4, -991.2] |
| 4 | Behavior-uniform | -0.140 [-0.205, -0.075] | +63.053 [+42.979, +83.127] | +28,945.3 [+19,424.0, +38,466.5] |
| 4 | MDL behavior | -0.165 [-0.230, -0.100] | +64.160 [+43.740, +84.580] | +28,653.4 [+19,117.0, +38,189.9] |
| 5 | Active | -0.195 [-0.287, -0.104] | -3.871 [-7.166, -0.575] | -2,578.9 [-3,966.0, -1,191.8] |
| 5 | Behavior-uniform | -0.190 [-0.269, -0.111] | +89.163 [+63.168, +115.157] | +41,477.4 [+29,032.6, +53,922.3] |
| 5 | MDL behavior | -0.195 [-0.287, -0.104] | +89.872 [+63.809, +115.934] | +41,158.6 [+28,616.7, +53,700.5] |

At depths 4 and 5, active selection reduced oracle queries by approximately 28.0% and 28.5% relative to fixed order. The paired 95% intervals for active-versus-fixed wall time and program evaluations exclude zero at both depths. This is a measurable advantage within this benchmark setup, not a general end-to-end efficiency claim: peak memory, energy, library construction, maintenance, and real-domain transfer remain unmeasured.

## Measurement boundaries

The reported end-to-end wall and CPU times include synthesis plus held-out validation for each policy/task. They exclude benchmark task generation and setup. Program-evaluation counters include candidate/operator executions tracked by the implementation and held-out executions, but do not include Python list/dictionary/set overhead. The benchmark does not measure peak RSS, memory allocation, energy, storage, maintenance, or deployment costs. These are not full-system cost measurements.

## Interpretation and next experiments

1. Retain active query selection as a promising query-budget heuristic. The output-reuse optimization removed avoidable repeated candidate execution; current data show lower query counts and candidate-evaluation means, but no statistically established wall-time improvement.
2. Do not promote behavior-uniform or MDL behavior normalization into the core NRA architecture on this evidence; both cost more here without improving held-out accuracy.
3. Test grammar mismatch, noisy/incomplete observations, and adversarial finite-signature collisions before trusting the policies.
4. Depths 4–5 are now complete at 200 unseen synthetic compositions each. Repeat the study in at least three structurally independent domains; current evidence remains a single known DSL.
5. Add peak memory and a complete amortized cost model, including discovery, conversion, execution, storage, maintenance, and reuse break-even at 1/10/100/1000 uses.

## Acceptance-gate status

This experiment does not pass any of the seven project-defined acceptance gates. It is one bounded synthetic composition study, not a primitive-discovery, cross-domain, robustness, full-efficiency, or independent-reproduction demonstration. Overall status remains **0/7 fully passed**.
