# Stateful learning: next evaluation protocol

## Objective

Move beyond the current clean, fully observed synthetic demonstration and test whether the stateful primitive learner is sample-efficient, robust to incomplete episodes, and able to recognize distribution changes.

This is an evaluation protocol, not a claim that the current learner already supports noise or nonstationarity.

## Track A — clean sample efficiency

For each hidden deterministic Mealy machine, generate one fixed test set and nested training sets (for example 4, 8, 16, 32, 64, 128 episodes). Keep the machine, event alphabet, output alphabet, episode-length distribution, and held-out sequences identical across methods. The default comparison must use the same training and held-out sequence length so a prefix tree is not structurally penalized for being asked to extrapolate beyond every observed trace. Longer-horizon evaluation is a separate, explicitly labelled extrapolation experiment.

Compare:
1. Prefix-tree transducer (memorization baseline; no state merging).
2. Current red/blue RPNI-style learner (greedy first-compatible merge).
3. Independent evidence-ranked Blue-Fringe-style Mealy learner (`stateful_edsm.py`). Candidate merges are ranked by the number of forced successor merges. This is an EDSM-inspired Mealy adaptation, not a claim of exact reproduction of a published DFA-EDSM implementation.
4. Generator oracle outputs, used only as scoring truth. This is not a learned baseline and must not be described as a lower bound.

Report:
- exact sequence accuracy and per-event accuracy;
- fraction of held-out sequences with fully defined transitions;
- number of inferred states and transitions;
- training episodes and total observed events;
- discovery time, prediction time, and serialized model bytes.

Do not compare only on training accuracy. Plot accuracy and model size against observed-event budget.


## Reproducible complexity sweep

Run each cell as an independent process so a failure or timeout in one tier does not discard the others. Keep the training and held-out horizons matched. The following matrix uses three independent seeds and the same budgets for every tier:

```bash
python -m research.nra_event.benchmark_stateful_sample_efficiency_sweep \
  --tasks 30 \
  --seeds 20261217 20261218 20261219 \
  --state-sizes 4 8 16 32 \
  --budgets 4 8 16 32 64 128 \
  --train-length 8 \
  --test-sequences 100 \
  --output stateful-sweep.json
```

The sweep writes one JSON document containing every seed-level run and a cross-seed aggregate. It compares prefix-tree memorization, the current greedy RPNI-style learner, and the independent evidence-ranked Mealy learner. Each metric retains its seed identity, including missing values, and reports the count of valid seeds. Use `--output` to save the JSON artifact; CI also uploads its small smoke-run output for inspection. Machine generation and episode-input generation use independent deterministic random streams, so the same seed/task uses paired training and held-out input sequences across complexity tiers. The aggregate reports the median and median absolute deviation (MAD) across per-seed task medians; it does not pool tasks across seeds. Use smaller `--tasks`, `--seeds`, `--state-sizes`, `--budgets`, or `--test-sequences` for smoke runs. Compare tiers using `median_generator_minimal_states`, not nominal state count: unreachable or behaviorally equivalent generated states are removed before scoring. Do not pool results across tiers until the per-tier distributions have been inspected. This matrix currently exercises the random Mealy family at the requested nominal sizes; the modular family remains a separate low-complexity control.

The sweep reports median and MAD across seed-level medians. This is descriptive dispersion, not a confidence interval; more seeds and a pre-registered inferential procedure are required for formal uncertainty claims.

## Track B — incomplete episodes

Randomly truncate episodes at several lengths while preserving the reset-to-reset prefix semantics. Compare all methods using the same truncated observations and fixed held-out sequences. The current implementation accepts shorter episodes, but its performance under a controlled truncation study has not yet been measured.

Do not silently treat missing internal events as truncation. Internal missing events require an explicit observation model and are out of scope for this track.

## Track C — corrupted outputs

Flip a controlled fraction of observed output symbols (for example 1%, 5%, 10%). The current deterministic learner rejects contradictory observations, so this track requires a separate noise-aware learner. Keep the clean deterministic oracle for scoring. Report both accuracy and confidence/abstention; a model must not turn uncertainty into fabricated certainty.

## Track D — nonstationary rules

Change the hidden transition/output function at a known episode boundary. Measure detection delay, false alarms before the change, and recovery accuracy after the change. The current learner assumes one stationary machine and is not expected to pass this track without an explicit change detector or segmented model.

## Reproducibility and safeguards

- Fixed public seeds and saved task-generation parameters.
- At least 30 independently generated machines per configuration.
- Same generated train/test episodes for every baseline.
- Separate model-building time from inference time.
- Measure serialized model size and process memory where feasible; do not infer RAM from Python object counts.
- Report medians and dispersion, not only means.
- Include negative results and all failed configurations.
- Run a second generator family not based on modular arithmetic before drawing conclusions.
- No transformer comparison until there is a meaningful sequence-learning task and a competent neural baseline trained with matched data and compute.

## Decision gates

Proceed only if the current learner beats the prefix-tree baseline on held-out accuracy or storage at a fixed observation budget without unacceptable inference cost. If it loses to a strong classical automata-learning baseline, retain the useful component but do not call it an NRA advantage. If the advantage disappears on a second generator family, classify the first result as generator-specific.

## Current status

The original clean modular benchmark passes (30/30 tasks and 960/960 held-out sequences on its recorded CI configuration). A separate sample-efficiency benchmark has now been implemented at `benchmark_stateful_sample_efficiency.py`. It compares prefix-tree memorization with the state-merging learner over nested budgets and two generator families (varied modular machines and random transition/output tables), using shared held-out sequences and reporting coverage, accuracy, model size, and timing.

The benchmark generators now prune unreachable states and apply deterministic Mealy partition refinement before producing the callable oracle. Per-task outputs record nominal, reachable, and minimized state counts; summary rows report their medians. Focused tests verify reachability and pairwise distinguishability of minimized states. The benchmark now defaults to same-horizon scoring (`test_length=None` resolves to `train_length`). Pass `--test-length` explicitly to run a shorter- or longer-horizon experiment; the JSON configuration labels the regime. A focused test module covers the default and explicit regimes plus invalid configurations. The random Mealy generator defaults to four nominal states/two inputs, and the benchmark now exposes `--random-mealy-states` so complexity tiers can be run independently (for example 4, 8, 16, and 32 nominal states). Actual reachable/minimal complexity varies by task and is recorded separately from nominal size. The multi-seed sweep and an independent evidence-ranked Mealy baseline are now implemented. The EDSM-style method is an independent implementation with an explicit Mealy-specific evidence score; it should not be represented as an exact port of a canonical DFA-EDSM algorithm. CI validation of this new baseline remains pending. The oracle supplies scoring labels only; it is not a reported learner baseline. These limitations remain open. The corrected benchmark has not yet produced a validated CI result. Tracks B–D remain planned: controlled truncation is not yet measured, corrupted outputs require a noise-aware learner, and nonstationarity requires a change detector. No robustness or generalization claim is made until those experiments run and pass.
