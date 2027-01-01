# G6 archived-result internal artifact recalculation — 2027-01-01

## Scope

This is an internal, independent recalculation of the archived G6 result from its raw per-seed JSON. It is **not** a fresh execution of the benchmark and is **not** an unaffiliated external reproduction. It verifies artifact integrity, row/seed/split structure, bootstrap summaries, confidence intervals, and budget arithmetic against the frozen benchmark implementation.

## Frozen inputs and integrity

- Frozen benchmark source commit: `167f6f85f243f96105a4031a4c91e4b957ffdf14`
- Source file: `research/nra_event/benchmark_g6_compositional_noise.py`
- Source blob SHA: `969c9e91cf41c8b5e3ad841f3eb0c3b9d2f6d24e`
- Original GitHub Actions run: `52754011349`
- Artifact ID: `18278225257`
- Downloaded ZIP SHA-256: `d169c81934d133af7766fc2cf8aca72c3c4a5d4cf5f190165724ac0f0e1795e2`
- Extracted JSON: `g6-compositional-noise.json`
- Raw JSON SHA-256: `098a4f446220dfc5ed8bda184ca1789e45180b21538b11f9a3b73133ab6209a3`

The downloaded archive contains exactly one JSON file. Its SHA-256 matches the previously recorded raw artifact hash.

## Recalculation performed

A standalone audit script using Python's standard `json`/hashing modules and NumPy recalculated the summaries from the raw `per_seed` observations, following the frozen source's paired estimand and percentile seed-cluster bootstrap:

- 30 seeds, exactly `20261201` through `20261230`.
- 4 conditions per seed (clean plus three stress levels).
- 16 composed tasks per seed; 480 seed/task split-audit rows.
- 100 held-out sequences per composed task.
- All 480 split rows report zero overlap between held-out inputs and component/direct training inputs.
- Recomputed 20,000-resample bootstrap intervals using the exact seed offsets in the frozen source (20261231–20261233 for primary comparator; 20261301–20261303 for output-bit-matched comparator).
- Recomputed clean/stress mean advantages, retention ratios, bootstrap 95% percentile intervals, valid-bootstrap fractions, and information-budget arithmetic.
- Every recalculated summary value and interval matches the stored artifact to absolute tolerance 1e-12.

Audit script used: `audit_g6_artifact.py` (local working audit file; not a benchmark source change).

## Recalculated results

### Primary direct EDSM comparator

| Stress bit-flip rate | Mean clean advantage | Mean stress advantage | Retention | 95% seed-bootstrap interval | >=80% lower-bound criterion |
|---|---:|---:|---:|---:|---|
| 1% | 0.366667 | 0.075000 | 0.204545 | [0.023529, 0.392675] | Fail |
| 5% | 0.366667 | 0.006250 | 0.017045 | [0.000000, 0.037975] | Fail |
| 10% | 0.366667 | 0.000000 | 0.000000 | [0.000000, 0.000000] | Fail |

### Output-bit-budget-matched direct-final-only comparator

| Stress bit-flip rate | Mean clean advantage | Mean stress advantage | Retention | 95% seed-bootstrap interval | >=80% lower-bound criterion |
|---|---:|---:|---:|---:|---|
| 1% | 0.427083 | -0.072917 | -0.170732 | [-0.369565, 0.004238] | Fail |
| 5% | 0.427083 | 0.004167 | 0.009756 | [0.000000, 0.025510] | Fail |
| 10% | 0.427083 | 0.000000 | 0.000000 | [0.000000, 0.000000] | Fail |

The frozen acceptance requires positive clean advantage and a lower 95% retention bound of at least 0.80 at every stress level. Neither comparator meets this. The artifact's overall threshold flag is false.

## Budget arithmetic cross-check

The protocol records:
- Component learners: 2 × 4 × 16 × 12 = 1,536 supervised output bits.
- Primary direct learner: 16 pairs × 8 episodes × 12 events × 2 output bits = 3,072 bits (2× component aggregate).
- Direct-final-only control: 16 × 8 × 12 × 1 = 1,536 bits (equal aggregate output-bit budget).
- Input event-symbol counts are matched as specified; the primary direct comparison is not output-bit matched. The direct-final-only comparator addresses this asymmetry.

The arithmetic in the artifact is internally consistent.

## Interpretation

The archived negative result is arithmetically and structurally reproducible from its raw artifact, including its exact seed-cluster bootstrap intervals. The matched-output-bit comparator also fails the frozen robustness threshold, so the failure is not explained solely by the primary comparator receiving twice the supervised output bits.

This recalculation does **not** establish:
- that the benchmark was freshly rerun from a clean clone;
- that the runtime environment is independently reconstructed;
- that the underlying learner implementation is free of all bugs;
- that the experiment generalizes beyond synthetic binary Mealy-machine composition;
- or that G7's unaffiliated independent-reproduction requirement is met.

The result remains a negative G6 finding for this frozen synthetic protocol. Do not discard it or tune the threshold to make it pass. A future method/configuration requires its own predeclared tuning and disjoint confirmation.

## Next step

Perform a fresh clean-clone rerun from the frozen source commit, after reconstructing the exact Python/dependency environment and validating all required source files. Compare the new raw artifact to the archived one at the per-seed/per-task level, not only by aggregate means. Keep this separate from any new selective-abstention tuning experiment.


## Additional seed-level diagnostic — stress degradation distribution

A second pass computed descriptive sign counts and means directly from the same 30 paired seed-level advantages. These are descriptive summaries, not additional hypothesis tests and not a replacement for the predeclared bootstrap estimand.

| Comparator | Condition | Mean paired advantage | Positive seeds | Negative seeds | Zero seeds |
|---|---|---:|---:|---:|---:|
| Primary direct EDSM | Clean | 0.366667 | 30 | 0 | 0 |
| Primary direct EDSM | 1% noise | 0.075000 | 19 | 10 | 1 |
| Primary direct EDSM | 5% noise | 0.006250 | 3 | 0 | 27 |
| Primary direct EDSM | 10% noise | 0.000000 | 0 | 0 | 30 |
| Output-bit-matched direct-final-only | Clean | 0.427083 | 30 | 0 | 0 |
| Output-bit-matched direct-final-only | 1% noise | -0.072917 | 8 | 17 | 5 |
| Output-bit-matched direct-final-only | 5% noise | 0.004167 | 2 | 0 | 28 |
| Output-bit-matched direct-final-only | 10% noise | 0.000000 | 0 | 0 | 30 |

Interpretation: the clean-condition advantage is present in every seed, but it largely collapses under noise. At 5% noise, 27/30 primary-comparator seeds and 28/30 bit-budget-matched seeds have exactly zero advantage; at 10%, every seed has zero advantage for both. The bit-budget-matched comparator is already negative on average at 1% noise. This clarifies that the aggregate failure is not driven by one or two outlier seeds; however, the seed-level observations are still paired outputs from this single synthetic protocol and do not establish real-world robustness.

No new benchmark execution occurred. No acceptance criterion changed.
