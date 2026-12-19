# Shared-mechanism discovery from I/O: 30-seed result

## Experimental setup

The existing end-to-end benchmark was wrapped in a paired multi-seed evaluation.
For each of 30 seeds:
- 12 training tasks were presented as six input/output examples each.
- Six motif/tail compositions were held out.
- Both methods used the same fixed nine-operator list-transformation DSL.
- Direct synthesis searched to depth 3.
- Library-assisted synthesis searched to depth 2, expecting learned macros to make shorter compositions possible.
- Exact predictions were checked on held-out inputs.

## Result

| Metric | Direct synthesis | Shared-library synthesis |
|---|---:|---:|
| Held-out exact tasks | 158 / 180 | 34 / 180 |
| Median paired exact-task difference | — | -4 per seed |
| Seeds where library method won | — | 0 / 30 |
| Seeds tied | — | 0 / 30 |
| Seeds where library method lost | — | 30 / 30 |
| Median learned primitive count | — | 0 |

The median candidate-count ratio (library search / direct search) was 0.318.
This is **not** a speedup result: the library learner found no reusable primitives
in the median run (indeed, the reported primitive count was zero across the
30-seed aggregate), and the library method searched to a shallower depth. Its
lower candidate count is therefore explained by doing less search while
solving substantially fewer held-out tasks.

## Interpretation

This is a negative result for the current end-to-end pipeline. Although
individual training tasks can be synthesized, selecting only the first
shortest-fitting program for each task does not produce recurring subprograms
for this task family. The learned library is empty, so it cannot support the
intended compositional generalization.

This exposes a concrete failure point: **single-solution program induction
throws away alternative programs that may share reusable structure across
tasks.**

## Next correction

Change training-time induction from returning one shortest solution to
retaining a bounded set of behaviorally valid candidate programs per task.
Then perform multi-task selection: choose candidates jointly to maximize
cross-task reusable structure while preserving exact agreement with every
demonstration. Validate any selected library on held-out inputs and compare
against:
1. the current single-solution baseline;
2. direct synthesis at equal maximum search depth;
3. a no-library candidate-set baseline.

Charge candidate enumeration, joint selection, library definitions, and
execution separately. Do not report candidate-count reduction as a runtime
gain without wall-clock measurements.

## Reproduction

The paired benchmark is
`research/nra_event/benchmark_shared_mechanism_multiseed.py`.
The workflow artifact is `shared-mechanism-multiseed`, produced by the
`NRA primitive-library generalization controls` workflow on commit
`0f9a96ad3e097be61cab18746d4d77eb219c98fb`.
