# Program-library discovery: held-out controls

## Result

The dedicated GitHub Actions run on commit `d6dc74e510d43ed2ae7c653dc2c03a3f5aea3aaa`
completed successfully. It ran 50 independent seeds (101–150), with 60 training
programs and 40 held-out programs per seed.

| Condition | Median net held-out token savings | MAD | Seeds with positive savings | Exact reconstruction |
|---|---:|---:|---:|---|
| Reusable motifs | +59 | 2 | 50/50 | 50/50 |
| Independent random sequences | -24 | 3 | 0/50 | 50/50 |
| Matched per-program permutations | -6 | 3 | 4/50 | 50/50 |

The matched control preserves each program's length and token multiset while
shuffling token order. Cost includes held-out encoded tokens, each learned
primitive's body, and one declaration token per primitive. Training-corpus
storage is excluded equally across conditions.

## Interpretation

On this synthetic benchmark, the learner captures reusable ordered subsequences:
the motif condition yields a consistent held-out compression benefit, while
the independent random and matched-permutation controls do not. Exact
reconstruction holds across every seed and condition.

This is a useful positive control for the narrow hypothesis that repeated
ordered structure can be extracted and reused from symbolic program traces.

## Limitations

- The tasks are synthetic token sequences, not source programs or real-world
  input/output behavior.
- The motif-generating process deliberately contains repeated motifs.
- The learner is a deterministic contiguous-subsequence compressor; this is
  not evidence of a new general-purpose learning architecture.
- Token savings do not imply lower execution time, RAM, energy, or model size.
- The current benchmark does not test whether a discovered primitive has
  semantics that transfer to new domains.
- Fifty seeds quantify variability within this generator; they do not replace
  independent datasets, strong program-synthesis baselines, or external
  reproduction.

## Reproduction

Workflow: `NRA primitive-library generalization controls`
Commit: `d6dc74e510d43ed2ae7c653dc2c03a3f5aea3aaa`
Artifact: `program-library-generalization-controls`

The artifact contains the per-seed JSON, including learned libraries and
held-out metrics. The benchmark and tests live alongside this report.

## Next falsification step

Move from token sequences to executable behavior. Generate training examples
from hidden state-transforming programs, infer candidate compositions from
input/output traces, and evaluate exact behavioral equivalence on held-out
inputs and generator variants. Compare against fixed operator-sequence
baselines and a standard program-library / common-subexpression baseline.
Charge discovery and compilation overhead. Report execution time separately
from description length; do not conflate the two.
