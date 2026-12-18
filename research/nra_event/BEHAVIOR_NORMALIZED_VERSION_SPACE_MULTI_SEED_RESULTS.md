# Behavior-Normalized Version-Space: Multi-Seed Results

**Status:** exploratory result; not an NRA acceptance-gate pass  
**Optimized implementation commit:** `9edef32b0bd154e6683769f11616c2a3c3dfa3fc`  
**Optimized workflow run:** `50360837440` (completed successfully)  
**Artifact:** `nra-version-space-multiseed-compositions` (55 JSON files; artifact ID `17254368243`)  
**Seeds:** 20261218–20261227

## Design

Four bounded-DSL synthesis/query policies are compared: `active`, `fixed`, `behavior_uniform`, and `mdl_behavior`. The benchmark uses a known nine-operator library, deterministic synthetic targets, disjoint training/query/signature-probe/held-out input pools, and held-out exact program validation.

- Composition controls: 10 seeds × 30 tasks at target depths 2 and 3 (300 tasks per depth); 4 training examples, 40 query inputs, 16 independent signature probes, and 100 held-out examples per task.
- Redundant-grammar controls: 10 seeds × 10 tasks at each of 0, 3, and 9 duplicate callable aliases (100 tasks per alias condition); target depth 2, 4 training examples, 25 query inputs, 16 probes, and 50 held-out examples per task.
- Confidence intervals: two-sided 95% Student-t intervals over ten seed-level means. Tasks are nested within seeds.

These are synthetic, known-DSL experiments. They do not establish open-ended primitive invention, cross-domain transfer, noisy-data robustness, or real-world performance.

## Composition results after query-output reuse optimization

Values are means per task; brackets are 95% seed-level confidence intervals.

### Target depth 2 (300 tasks)

| Policy | Oracle queries | Held-out exact-task rate | Program evaluations | End-to-end wall ms |
|---|---:|---:|---:|---:|
| Active | 0.303 [0.254, 0.353] | 1.000 [1.000, 1.000] | 1,606.0 [1,515.6, 1,696.3] | 2.586 [2.452, 2.719] |
| Fixed | 0.353 [0.285, 0.422] | 1.000 [1.000, 1.000] | 1,631.5 [1,540.4, 1,722.5] | 2.565 [2.415, 2.715] |
| Behavior-uniform | 0.310 [0.254, 0.366] | 1.000 [1.000, 1.000] | 1,790.7 [1,680.8, 1,900.6] | 2.864 [2.692, 3.037] |
| MDL behavior | 0.303 [0.254, 0.353] | 1.000 [1.000, 1.000] | 1,785.5 [1,678.1, 1,892.9] | 2.884 [2.727, 3.042] |

### Target depth 3 (300 tasks)

| Policy | Oracle queries | Held-out exact-task rate | Program evaluations | End-to-end wall ms |
|---|---:|---:|---:|---:|
| Active | 0.210 [0.154, 0.266] | 1.000 [1.000, 1.000] | 1,713.0 [1,596.6, 1,829.5] | 2.818 [2.644, 2.993] |
| Fixed | 0.247 [0.165, 0.328] | 1.000 [1.000, 1.000] | 1,741.9 [1,595.7, 1,888.2] | 2.846 [2.631, 3.060] |
| Behavior-uniform | 0.210 [0.154, 0.266] | 1.000 [1.000, 1.000] | 1,903.1 [1,756.4, 2,049.7] | 3.142 [2.908, 3.377] |
| MDL behavior | 0.203 [0.156, 0.250] | 1.000 [1.000, 1.000] | 1,899.8 [1,758.4, 2,041.1] | 3.163 [2.911, 3.414] |

### Paired seed-level differences versus fixed

Differences are policy minus fixed; brackets are 95% paired Student-t intervals over the ten seed-level differences.

| Depth | Policy | Oracle queries/task | Wall ms/task | Program evaluations/task |
|---|---|---:|---:|---:|
| 2 | Active | -0.050 [-0.078, -0.022] | +0.021 [-0.013, +0.054] | -25.5 [-45.8, -5.2] |
| 2 | Behavior-uniform | -0.043 [-0.073, -0.013] | +0.300 [+0.223, +0.376] | +159.2 [+130.3, +188.2] |
| 2 | MDL behavior | -0.050 [-0.078, -0.022] | +0.319 [+0.273, +0.366] | +154.1 [+129.6, +178.5] |
| 3 | Active | -0.037 [-0.073, -0.0003] | -0.027 [-0.088, +0.034] | -28.9 [-66.1, +8.3] |
| 3 | Behavior-uniform | -0.037 [-0.073, -0.0003] | +0.297 [+0.258, +0.336] | +161.1 [+139.2, +183.1] |
| 3 | MDL behavior | -0.043 [-0.094, +0.007] | +0.317 [+0.225, +0.409] | +157.8 [+131.5, +184.1] |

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

## Measurement boundaries

The reported end-to-end wall and CPU times include synthesis plus held-out validation for each policy/task. They exclude benchmark task generation and setup. Program-evaluation counters include candidate/operator executions tracked by the implementation and held-out executions, but do not include Python list/dictionary/set overhead. The benchmark does not measure peak RSS, memory allocation, energy, storage, maintenance, or deployment costs. These are not full-system cost measurements.

## Interpretation and next experiments

1. Retain active query selection as a promising query-budget heuristic. The output-reuse optimization removed avoidable repeated candidate execution; current data show lower query counts and candidate-evaluation means, but no statistically established wall-time improvement.
2. Do not promote behavior-uniform or MDL behavior normalization into the core NRA architecture on this evidence; both cost more here without improving held-out accuracy.
3. Test grammar mismatch, noisy/incomplete observations, and adversarial finite-signature collisions before trusting the policies.
4. Expand composition testing to depths 4–5 and at least 200 unseen compositions per depth, then repeat in at least three structurally independent domains.
5. Add peak memory and a complete amortized cost model, including discovery, conversion, execution, storage, maintenance, and reuse break-even at 1/10/100/1000 uses.

## Acceptance-gate status

This experiment does not pass any of the seven project-defined acceptance gates. It is one bounded synthetic composition study, not a primitive-discovery, cross-domain, robustness, full-efficiency, or independent-reproduction demonstration. Overall status remains **0/7 fully passed**.
