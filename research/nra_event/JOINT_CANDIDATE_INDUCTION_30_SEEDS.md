# Joint candidate-set induction: 30-seed result

## Setup

The CI benchmark ran 30 seeds. For each seed:
- 12 training tasks, each with six input/output examples;
- six held-out motif/tail compositions;
- a fixed nine-operator list-transformation DSL;
- all exact-fit candidate programs enumerated through depth 3 for training;
- candidate selection based on phrases supported across distinct tasks;
- held-out comparison against direct depth-3 synthesis and direct depth-2 synthesis.

The benchmark records exact behavioral agreement on held-out inputs, candidate counts, training enumeration time, and library definition size.

## Results

| Metric | Direct depth 3 | Direct depth 2 | Joint library (depth 2) |
|---|---:|---:|---:|
| Held-out exact tasks | 158/180 | 30/180 | 120/180 |
| Median exact tasks per seed | 5 | 1 | 4 |
| Mean candidates examined per held-out task | 256.59 | 83.42 | 99.62 |

Additional library observations:
- A non-empty library was discovered in all 30 seeds.
- Median library size: 2 primitives.
- Median library definition cost: 6 tokens.
- Joint candidate enumeration examined 9,828 training candidates per seed.
- Median enumeration time: 13.56 ms in the CI environment.
- Library synthesis beat direct depth 2 in all 30 seeds, by a median of 3 exact tasks per seed.
- Against direct depth 3, the library method won 2 seeds, tied 6, and lost 22; median paired difference was -1 exact task per seed.
- Its held-out candidate count was about 1.25x direct depth 2, not lower.

## Interpretation

This is a meaningful improvement over the previous single-solution library pipeline (34/180 exact), but it does **not** beat the direct depth-3 baseline (158/180). It also does not establish a search-efficiency gain: library synthesis uses more candidate evaluations than direct depth 2, and candidate discovery adds a separate training-time cost.

The positive result is narrower: retaining multiple exact-fit training programs enables a non-empty shared library and improves held-out exactness substantially over a depth-2 direct-search control.

## Main bottleneck

The current method selects candidates using phrase support, but the selected library still fails to preserve enough of the task-specific structure needed for held-out behavior. The benchmark also reveals that the library's candidate-search space is not yet cheaper than direct depth-2 search.

## Next experiment

Replace independent per-task candidate selection with a global objective over the selected program set:
1. maximize cross-task reusable phrase savings after charging library definitions;
2. require every selected program to remain exactly consistent with that task's training examples;
3. use deterministic coordinate descent or beam search over candidate choices;
4. compare against current joint selection, depth-2 direct search, and depth-3 direct search;
5. report held-out exactness, total candidate evaluations, discovery time, synthesis time, and library definition cost separately.

No claim of general-purpose program induction or runtime speedup is warranted from this synthetic DSL benchmark.
