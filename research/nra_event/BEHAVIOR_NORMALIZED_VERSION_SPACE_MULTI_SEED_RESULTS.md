# Behavior-Normalized Version-Space: Multi-Seed Results

**Status:** exploratory result; not an NRA acceptance-gate pass  
**Source branch:** `research/nra-library-generalization-controls`  
**Benchmark source commit:** `414c859f13e83b7c799a9e52839e52956a5e491b`  
**Workflow run:** `50357551974` (completed successfully)  
**Artifact:** `nra-version-space-multiseed-compositions` (55 JSON files; artifact ID `17253264484`)  
**Seeds:** 20261218–20261227

## Design

The benchmark compares four bounded-DSL synthesis/query policies: `active`, `fixed`, `behavior_uniform`, and `mdl_behavior`. It uses a known nine-operator library, deterministic synthetic targets, disjoint training/query/signature-probe/held-out input pools, and held-out exact program validation.

- Composition controls: 10 seeds × 30 tasks at target depths 2 and 3 (300 tasks per depth); 4 training examples, 40 query inputs, 16 independent signature probes, and 100 held-out examples per task.
- Redundant-grammar controls: 10 seeds × 10 tasks at each of 0, 3, and 9 duplicate callable aliases (100 tasks per alias condition); target depth 2, 4 training examples, 25 query inputs, 16 probes, and 50 held-out examples per task.
- Confidence intervals: two-sided 95% Student-t intervals over the ten seed-level means. Tasks are nested within seeds.

These are synthetic, known-DSL experiments. They do not establish open-ended primitive invention, cross-domain transfer, noisy-data robustness, or real-world performance.

## Composition results

Values are mean per task; bracketed values are 95% seed-level confidence intervals.

### Target depth 2 (300 tasks)

| Policy | Oracle queries | Held-out exact-task rate | Program evaluations | End-to-end wall ms |
|---|---:|---:|---:|---:|
| Active | 0.303 [0.254, 0.353] | 1.000 [1.000, 1.000] | 1,678.4 [1,581.1, 1,775.8] | 2.679 [2.556, 2.802] |
| Fixed | 0.353 [0.285, 0.422] | 1.000 [1.000, 1.000] | 1,631.5 [1,540.4, 1,722.5] | 2.559 [2.437, 2.682] |
| Behavior-uniform | 0.310 [0.254, 0.366] | 1.000 [1.000, 1.000] | 1,864.4 [1,744.7, 1,984.1] | 2.980 [2.813, 3.148] |
| MDL behavior | 0.303 [0.254, 0.353] | 1.000 [1.000, 1.000] | 1,858.3 [1,742.7, 1,973.9] | 2.982 [2.817, 3.147] |

### Target depth 3 (300 tasks)

| Policy | Oracle queries | Held-out exact-task rate | Program evaluations | End-to-end wall ms |
|---|---:|---:|---:|---:|
| Active | 0.210 [0.154, 0.266] | 1.000 [1.000, 1.000] | 1,759.3 [1,620.3, 1,898.3] | 2.885 [2.676, 3.094] |
| Fixed | 0.247 [0.165, 0.328] | 1.000 [1.000, 1.000] | 1,741.9 [1,595.7, 1,888.2] | 2.823 [2.606, 3.040] |
| Behavior-uniform | 0.210 [0.154, 0.266] | 1.000 [1.000, 1.000] | 1,949.3 [1,779.9, 2,118.7] | 3.179 [2.911, 3.446] |
| MDL behavior | 0.203 [0.156, 0.250] | 1.000 [1.000, 1.000] | 1,945.3 [1,782.8, 2,107.8] | 3.190 [2.930, 3.449] |

### Paired differences versus fixed

Paired seed-level differences (policy minus fixed), with 95% paired Student-t intervals:

| Depth | Policy | Oracle queries/task | Wall ms/task | Program evaluations/task |
|---|---|---:|---:|---:|
| 2 | Active | -0.050 [-0.078, -0.022] | +0.119 [+0.091, +0.148] | +47.0 [+31.2, +62.8] |
| 2 | Behavior-uniform | -0.043 [-0.073, -0.013] | +0.421 [+0.352, +0.489] | +233.0 [+193.8, +272.1] |
| 2 | MDL behavior | -0.050 [-0.078, -0.022] | +0.422 [+0.351, +0.494] | +226.8 [+196.3, +257.3] |
| 3 | Active | -0.037 [-0.073, -0.0003] | +0.062 [+0.043, +0.081] | +17.4 [+1.9, +32.8] |
| 3 | Behavior-uniform | -0.037 [-0.073, -0.0003] | +0.355 [+0.299, +0.412] | +207.4 [+179.6, +235.2] |
| 3 | MDL behavior | -0.043 [-0.094, +0.007] | +0.366 [+0.312, +0.421] | +203.3 [+179.0, +227.7] |

Active selection therefore reduces oracle queries versus fixed selection in this benchmark, but increases candidate evaluations and measured runtime. The query reduction is not an end-to-end efficiency win.

## Redundant-grammar control

All policies retained 100/100 held-out exact tasks and resolved 100/100 tasks on the finite query pool in each alias condition.

| Duplicate aliases | Policy | Oracle queries/task | Program evaluations/task | Wall ms/task |
|---:|---|---:|---:|---:|
| 0 | Active | 0.090 | 205.5 | 0.375 |
| 0 | Fixed | 0.100 | 203.2 | 0.348 |
| 0 | Behavior-uniform | 0.090 | 241.2 | 0.404 |
| 0 | MDL behavior | 0.090 | 241.2 | 0.406 |
| 3 | Active | 0.090 | 380.1 | 0.526 |
| 3 | Fixed | 0.100 | 376.2 | 0.500 |
| 3 | Behavior-uniform | 0.090 | 449.3 | 0.584 |
| 3 | MDL behavior | 0.090 | 449.3 | 0.572 |
| 9 | Active | 0.090 | 781.6 | 1.005 |
| 9 | Fixed | 0.100 | 773.7 | 0.963 |
| 9 | Behavior-uniform | 0.090 | 917.2 | 1.151 |
| 9 | MDL behavior | 0.090 | 917.2 | 1.134 |

Duplicate aliases substantially increase work for every policy. Behavior-class normalization did not neutralize this grammar-size cost. This result is limited to exact duplicate callables and the tested finite signatures.

## Measurement boundaries

The reported end-to-end wall and CPU times include synthesis plus held-out validation for each policy/task. They exclude benchmark task generation and setup. Program-evaluation counters include candidate/operator executions tracked by the implementation and held-out executions, but do not include Python list/dictionary/set overhead. The benchmark does not measure peak RSS, memory allocation, energy, storage, maintenance, or deployment costs. These are not full-system cost measurements.

## Interpretation and next experiments

1. Keep active query selection as a promising query-budget heuristic, not an efficiency claim.
2. Do not promote behavior-uniform or MDL behavior normalization into the core NRA architecture on this evidence; both cost more here without improving held-out accuracy.
3. Test grammar mismatch, noisy/incomplete observations, and adversarial finite-signature collisions before trusting the policies.
4. Expand composition testing to depths 4–5 and at least 200 unseen compositions per depth, then repeat in at least three structurally independent domains.
5. Add peak memory and a complete amortized cost model, including discovery, conversion, execution, storage, maintenance, and reuse break-even at 1/10/100/1000 uses.

## Acceptance-gate status

This experiment does not pass any of the seven project-defined acceptance gates. It is one bounded synthetic composition study, not a primitive-discovery, cross-domain, robustness, full-efficiency, or independent-reproduction demonstration. Overall status remains **0/7 fully passed**.
