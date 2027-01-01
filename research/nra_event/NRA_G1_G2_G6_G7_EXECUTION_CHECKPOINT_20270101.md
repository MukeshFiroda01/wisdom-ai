# NRA G1/G2/G6/G7 execution checkpoint — 2027-01-01

This checkpoint records work performed after the priority correction. G1, G2, G6 and G7 are the active outstanding workstreams. No PR was merged and no gate threshold was changed.

## G1 — primitive discovery / false-discovery calibration

- Active PR: https://github.com/MukeshFiroda01/wisdom-ai/pull/85
- Head: `fa3bf3c4265718d96e3eb82c978add660ee91ec5`
- The common-random-number dimensionality sweep preserves the same 12 core predictors and response-noise draws while adding nuisance dimensions.
- The alternative-null audit adds requested-task-denominator acceptance and independent-test coverage rates with seed-cluster bootstrap intervals, retaining tested-only rates separately.
- Runs `53098113497` (alternative-null audit) and `53098113507` (pytest) remained queued at the latest inspection. No artifacts or new G1 result were available.
- Current workflow job list for run `53098113497` contained only the queued workload-profile and regression jobs; the 210 family/seed matrix and aggregate are downstream of regression and have not produced results.
- No G1 passage is claimed. The <=1% false-discovery criterion remains frozen.

## G2 — unseen-task generalisation / external benchmark

- New PR: https://github.com/MukeshFiroda01/wisdom-ai/pull/100
- Branch: `research/g2-psb2-gcd-pilot-20270101`
- Latest head: `a5a1b905b9391dcbf3e59304f2973fcedfe40b42`
- Adds `benchmark_psb2_gcd_pilot.py`, strict PSB2 GCD schema/label validation, tests, and a dedicated workflow.
- Uses the existing PSB2 1.0.1 dataset-level MIT metadata and local seeded adapter; all edge cases remain in training; random rows are deduplicated and train/test are disjoint.
- Pilot design: 200 training examples, 2,000 held-out examples, bounded-loop integer synthesis, exact conventional `math.gcd` reference, synthesis wall/CPU time and peak Python allocation.
- Workflow run `53098673783` was queued from the initial workflow commit `7392d669aa61aeb4d2128f0ade6fd105827ad48c`; the subsequent artifact newline fix is at head `a5a1b905b9391dcbf3e59304f2973fcedfe40b42`. The final-head workflow has not yet returned a completed run.
- Evidence boundary: one PSB2 problem family and the existing bounded-loop synthesizer only. It does not evaluate the nine-operator shared-library selector and cannot satisfy 200 unseen task families or pass G2.

## G6 — robustness

### Existing 30-seed confirmatory result

- Source branch: `research/g6-hierarchical-suffix-denoising-20261229`
- Frozen source commit: `167f6f85f243f96105a4031a4c91e4b957ffdf14`
- Workflow: `52754011349`
- Raw artifact ID: `18278225257`
- Artifact ZIP SHA-256: `d169c81934d133af7766fc2cf8aca72c3c4a5d4cf5f190165724ac0f0e1795e2`
- Raw JSON SHA-256: `098a4f446220dfc5ed8bda184ca1789e45180b21538b11f9a3b73133ab6209a3`
- Regression, tuning and base confirmatory jobs succeeded; the hierarchical confirmatory-selection job failed safely because the tuning artifact had no configuration with complete retention intervals.
- 30 independent seeds; 16 composed tasks/seed; 480 split-audit rows; zero component/direct train-test overlaps.
- Output-bit-matched direct-final-only comparator: clean advantage 0.4271; stress advantages -0.0729, 0.0042, 0.0000; retention estimates -0.1707, 0.0098, 0.0000; 95% seed-cluster intervals [-0.3696, 0.0042], [0.0000, 0.0255], [0.0000, 0.0000].
- Information-richer direct comparator also failed all stress levels. Frozen 80% lower-bound requirement not met. This is a genuine negative result, not a CI defect.

### New selective-denoiser experiment

- New PR: https://github.com/MukeshFiroda01/wisdom-ai/pull/99
- Branch: `research/g6-selective-abstention-confirmatory-20270101`
- Head: `62b5e5e8f1c2aad87a3c1a9bb863ef4d1f0bdd88`
- Adds a dedicated pinned-dependency workflow for regression tests and the predeclared three-denoiser/six-configuration tuning sweep on ten disjoint tuning seeds.
- Runs `53098573517` (tuning) and `53098573384` (tests) were queued at latest inspection. No tuning artifact or candidate selection result is available yet.
- This is tuning only. No confirmatory rerun or G6 passage is claimed.

## G7 — independent reproduction

- Existing PR #91 remains open: https://github.com/MukeshFiroda01/wisdom-ai/pull/91
- Added `research/nra_event/G7_G6_NEGATIVE_RESULT_REPRODUCTION.md` with a clean-clone command for reproducing the frozen G6 negative result, exact source commit, environment observed in CI, original run/artifact IDs, raw SHA-256, and six retention estimands to compare.
- The handoff explicitly states that author-run CI is not independent reproduction.
- Since the G6 retention estimands can be signed or near zero, a relative ±20% tolerance is not automatically meaningful; an external evaluator must preregister a suitable absolute/normalized tolerance before seeing the reproduction result. This does not alter G6's 80% robustness floor.
- G7 validation workflow run `53098605425` remained queued. No independent group has submitted a reproduction. G7 remains open.

## Latest workflow queue snapshot

- G1: `53098113497`, `53098113507` queued; no artifacts.
- G2: `53098673783` queued from the pre-newline-fix commit; no artifacts.
- G6: `53098573517`, `53098573384` queued; no artifacts.
- G7: `53098605425` queued; no artifacts.

## Decision

Official bounded milestone scoreboard remains 3/7 (G3, G4, G5). G1, G2 and G6 remain unpassed; G7 remains open. The new G2 pilot and G6 selective-denoiser sweep are not results until their workflows complete and raw artifacts are inspected. No merge, no threshold change, and no evidence promotion based solely on code, documentation, or CI regression tests.
