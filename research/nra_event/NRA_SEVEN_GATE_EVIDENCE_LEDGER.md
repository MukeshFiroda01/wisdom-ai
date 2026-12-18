# NRA Seven-Gate Evidence Ledger

**Branch:** `research/nra-library-generalization-controls`  
**Ledger revision:** created after commit `691b0648cd178f39f1adf07d38053a7a371856dd`  
**Overall acceptance:** **0/7 fully passed**  
**Purpose:** one decision-oriented index of current evidence, what it supports, and what is still required. This ledger does not change acceptance thresholds.

## Fixed acceptance criteria

| Gate | Required threshold |
|---|---|
| G1 — Primitive discovery | ≥99% exact correctness and ≤1% false discoveries |
| G2 — Generalization | ≥95% on 200 unseen tasks |
| G3 — Composition | ≥90% on 200 unseen compositions, depths 2–5 |
| G4 — Cross-domain transfer | At least 3 independent domains |
| G5 — Efficiency | ≥10% end-to-end cost reduction; lower bound of 95% CI >5% |
| G6 — Robustness | Retain ≥80% of clean-condition advantage under stress |
| G7 — Independent reproduction | Within ±20%; preferably two independent groups |

These are project acceptance thresholds, not universal scientific standards. A gate is marked passed only when the complete protocol and all its required controls are satisfied.

## Gate-by-gate status

### G1 — Primitive discovery
**Status: PARTIAL EVIDENCE; NOT PASSED.**

Evidence:
- Affine primitive discovery: 600/600 exact held-out recoveries with negatives rejected in the bounded supplied family.
- Polynomial and hybrid primitive results are bounded to supplied hypothesis families.
- Sparse-affine distribution-shift results show a serious failure mode under near-collinearity: 528/900 correct, 312 abstentions, 60 wrong accepted; false discovery among accepted results 10.20%.
- Contextual mean discovery falsely accepts variance-only changes; the December 18 audit reports positive validation gains that do not translate into clean-mean recovery.

Sources: `BEHAVIORAL_PRIMITIVE_DISCOVERY.md`, `CONTEXTUAL_SPARSE_AFFINE.md`, `DECEMBER_18_RESEARCH_EVIDENCE_AUDIT.md`.

Missing for pass:
1. Freeze primitive grammar, discovery thresholds, and false-discovery definition before evaluation.
2. Evaluate at least 200 genuinely unseen tasks with independent task generators or public datasets, not only seeds from the same generator.
3. Report exact correctness and false discoveries with uncertainty, including abstentions and coverage.
4. Include strong conventional discovery baselines and negative controls for confounding, collinearity, noise, and grammar mismatch.

### G2 — Generalization
**Status: PARTIAL EVIDENCE; NOT PASSED.**

Evidence:
- The behavior-normalized version-space study reports 100% held-out exact-task accuracy across 200 tasks at each of depths 4 and 5, and 300 tasks at each of depths 2 and 3.
- These tasks use one known nine-operator DSL and deterministic synthetic targets. The held-out inputs are disjoint, but the task family and DSL are known.
- Stateful and symbolic studies also show bounded generalization, with clear degradation under larger alphabets and incomplete episodes.

Source: `BEHAVIOR_NORMALIZED_VERSION_SPACE_MULTI_SEED_RESULTS.md`; `STATEFUL_LEARNING_AND_STRUCTURAL_ROBUSTNESS_RESULTS.md`.

Missing for pass:
1. Establish the exact gate's 200-task test set as unseen at the task-generator/domain level, not merely unseen instances in the same DSL.
2. Add grammar mismatch, noisy observations, incomplete observations, and adversarial signature-collision controls.
3. Compare against program synthesis, symbolic regression, and direct algorithms with matched information and compute budgets.
4. Publish per-task outcomes, confidence intervals, exclusions, and abstention/coverage.

### G3 — Composition
**Status: STRONG BOUNDED EVIDENCE; NOT PASSED.**

Evidence:
- Version-space composition: depth 2: 300 tasks; depth 3: 300; depth 4: 200; depth 5: 200. Every policy reached 100% held-out exact-task accuracy on this finite known-DSL benchmark.
- Active query selection reduced query counts versus fixed order. At depths 4 and 5, paired wall-time differences were statistically below zero, but the absolute savings were about 0.51% and 0.64%, not the G5 threshold.
- A separate reusable stateful composition experiment had intermediate-symbol supervision and unequal information budgets; it is not a fair sample-efficiency win.

Sources: `BEHAVIOR_NORMALIZED_VERSION_SPACE_MULTI_SEED_RESULTS.md`, `DECEMBER_18_RESEARCH_EVIDENCE_AUDIT.md`.

Missing for pass:
1. Freeze a 200+ task held-out suite across composition depths 2–5 with no task-generator leakage.
2. Include unseen primitives, grammar variants, noisy/incomplete traces, and compositional negative controls.
3. Compare direct solving, standard synthesis, and learned composition under matched oracle/information budgets.
4. Demonstrate ≥90% on the full predeclared suite, not only accepted/easy subsets.

### G4 — Cross-domain transfer
**Status: NOT PASSED; NO QUALIFYING THREE-DOMAIN DEMONSTRATION.**

Current evidence spans multiple *synthetic problem families*, but that is not equivalent to transfer across three independent domains. The repository audit identifies fragmented workstreams rather than one end-to-end learner tested across independent domains.

Source: `OVERALL_ARCHITECTURE_AUDIT_AND_RESEARCH_DIRECTIONS.md`.

Missing for pass:
1. Select at least three structurally independent domains and public or independently sourced task suites.
2. Freeze one representation/learning protocol before transfer evaluation.
3. Measure zero-shot and adaptation performance, sample/compute budgets, and domain-specific baselines.
4. Demonstrate transfer without hand-authoring domain-specific rules after seeing the test tasks.

### G5 — Efficiency
**Status: NOT PASSED.**

Evidence:
- Active version-space selection at depths 4–5 improves wall time by only about 0.51% and 0.64% relative to fixed order in that benchmark.
- Predictive-state incremental update reduces transition evaluations from 125,250 to 500 for a 500-step sequence, but this is an operation-count result. It does not establish lower wall time, RSS, energy, or total cost; stale transition models still drift.
- Compact finite transformation representations show large speed advantages in a narrow known family, not a general end-to-end architecture advantage.
- Existing studies do not jointly account for discovery/training, conversion/compilation, warmup, inference, updates, storage, maintenance, and reuse break-even.

Sources: `BEHAVIOR_NORMALIZED_VERSION_SPACE_MULTI_SEED_RESULTS.md`, `PREDICTIVE_STATE_UPDATES.md`, `DECEMBER_18_RESEARCH_EVIDENCE_AUDIT.md`, `ACTIVATION_BACKEND_RESULTS.md`.

Missing for pass:
1. Run matched end-to-end baselines at equal quality and coverage.
2. Measure wall-clock median/p95, CPU, process RSS, allocations, persistent storage, update/retraining, and energy where available.
3. Include setup/discovery/compile costs and amortized cost at reuse counts 1, 10, 100, and 1,000.
4. Use independent seeds and paired uncertainty intervals; require ≥10% saving with 95% CI lower bound >5%.
5. Avoid using operation counts or tracemalloc alone as substitutes for hardware cost.

### G6 — Robustness
**Status: PARTIAL NEGATIVE EVIDENCE; NOT PASSED.**

Evidence:
- Contextual mean discovery fails variance-only negative controls and has false-acceptance concerns.
- Sparse-affine discovery degrades under near-collinearity, with a material wrong-acceptance rate at useful coverage.
- Stateful recovery degrades sharply with truncated episodes and larger alphabets.
- Residual drift detection is calibrated on limited synthetic linear systems and confuses increased noise with mechanism drift.

Sources: `DECEMBER_18_RESEARCH_EVIDENCE_AUDIT.md`, `STATEFUL_LEARNING_AND_STRUCTURAL_ROBUSTNESS_RESULTS.md`, `RESIDUAL_DRIFT_DETECTION_RESULTS.md`.

Missing for pass:
1. Define clean-condition advantage and stress-retention calculation before testing.
2. Evaluate distribution shift, noise, missingness/truncation, adversarial collisions, mechanism changes, and out-of-family tasks.
3. Include null controls and multiple-candidate error control.
4. Report all-task performance, accepted-only performance, abstention, coverage, calibration, and confidence intervals.
5. Require ≥80% retained advantage on the predeclared stress suite.

### G7 — Independent reproduction
**Status: NOT PASSED.**

Evidence:
- GitHub Actions reruns and multiple seeds provide internal reproducibility checks, not independent reproduction.
- Latest branch commit `691b0648cd178f39f1adf07d38053a7a371856dd` completed main tests, NRA research primitive tests, primitive-library generalization controls, and version-space benchmark successfully.
- One duplicate version-space workflow failed at checkout; the successful run completed the benchmark stages. This is a CI event issue, not evidence for or against the scientific hypothesis.

Missing for pass:
1. Freeze source, protocol, thresholds, seeds, datasets, and baseline implementations.
2. Have an independent person/group reproduce from the frozen instructions and artifacts without relying on the original run environment.
3. Compare exact metrics and uncertainty; require results within ±20%.
4. Prefer a second independent reproduction group.

## Immediate research priorities

1. **Repair contextual validation first:** variance-aware null, multiplicity control, frozen thresholds, independent task calibration. Current false-acceptance behaviour blocks trustworthy discovery claims.
2. **Finish the predictive-state full-cost benchmark:** compare replay, incremental update, and memoization with matched predictions; measure repeated wall/CPU time, process RSS, allocations, retained storage, and setup/update costs; report break-even at 1/10/100/1,000 reuse.
3. **Externalize the composition evaluation:** use public, independently defined task families and strong synthesis/direct-algorithm baselines; preserve the existing 7-gate thresholds.
4. **Build the cross-domain protocol:** select three structurally independent domains before tuning.
5. **Prepare reproduction package:** pinned environment, frozen data splits, manifests, one-command runner, raw per-task outputs, and independent instructions.

## Evidence hygiene rules

- A successful workflow means the scripted run completed; it does not mean a hypothesis passed.
- Synthetic task families are not independent real-world domains.
- Held-out examples are not necessarily unseen tasks or unseen generators.
- Abstentions must remain in all-task coverage and error accounting.
- Operation counts are not wall-clock, energy, or end-to-end cost.
- Own reruns and seed replication are not independent reproduction.
- Preserve negative and inconclusive results; do not tune thresholds after seeing held-out outcomes.
- Never promote a partial result to a gate pass without the full criterion and controls.

**Current decision:** retain the candidate mechanisms as research hypotheses. Do not claim that NRA is a superior general architecture, a transformer replacement, or a validated efficiency breakthrough. Current evidence is useful precisely because it identifies where the candidate succeeds narrowly and where it fails.


## New verification: prefix-sharing benchmark (run 50376149767)

The latest successful version-space workflow on commit `691b0648cd178f39f1adf07d38053a7a371856dd` produced artifact ID `17264305832` with the prefix-sharing benchmark. Ten seeds and seven timing repeats per method were run at each depth; exact candidate equivalence was asserted.

| Depth | Mean wall-time saving | Paired 95% CI | Operator applications (baseline → prefix) | Peak Python allocation (baseline → prefix) |
|---:|---:|---:|---:|---:|
| 2 | -5.2% | -24.3% to +13.9% | 184.7 → 102.7 | 7.5 → 12.3 KB |
| 3 | 7.9% | 1.7% to 14.0% | 2,564.6 → 934.8 | 48.1 → 110.9 KB |
| 4 | 17.1% | 11.8% to 22.3% | 32,066.8 → 8,684.9 | 403.9 KB → 1.64 MB |
| 5 | 23.1% | 19.8% to 26.3% | 362,278.3 → 76,974.6 | 745.9 KB → 16.82 MB |

Interpretation:
- Exact candidate equivalence held across the tested seeds/depths.
- Prefix reuse reduced counted operator applications at every depth.
- Wall-time evidence is positive at depths 3–5; depth 2 shows no reliable saving.
- The speedup comes with a substantial allocation penalty: at depth 5, peak Python allocations are about 22.6× the baseline. This is a serious memory trade-off, not a free optimization.
- The benchmark uses a known synthetic DSL and tracemalloc, not process RSS or energy. It does not establish G5: it is a narrow component-level result, and total end-to-end cost plus memory/energy and reuse accounting remain incomplete.

Source artifact: GitHub Actions run 50376149767, artifact 17264305832, file `prefix-sharing.json`. This section is an addition to the ledger; it does not change the overall 0/7 acceptance status.


## New verification: predictive-state full-cost benchmark

The ten-seed isolated-process benchmark was rerun successfully on revision `0d9e1e3ad040e167318246befa4ebeab2ae3628f`. Report: `PREDICTIVE_STATE_FULL_COST_RESULTS.md`; workflow run 50384947288; artifact 17265297960.

- All methods produced the same trajectory to floating-point precision (RMSE approximately 2e-15).
- Full-prefix replay: 14.2308 ms mean inference wall time, 7,260 transition evaluations.
- Ordinary incremental update: 0.3912 ms, 120 evaluations.
- Prefix memoization: 0.4551 ms, 120 evaluations.
- Incremental vs replay relative wall saving: 97.25% (paired 95% CI 97.17–97.33%). This is an expected advantage over deliberately quadratic replay, not evidence of NRA novelty.
- Memoization is 0.0639 ms slower than incremental and has 50,824 bytes peak Python allocation versus 8,632 bytes for incremental.
- All methods return the same 7,680-byte trajectory. The memoization implementation's temporary prefix cache is not retained by the returned object; its overhead is captured in peak allocation/RSS.
- Process peak RSS includes interpreter/import baseline and differs only modestly in this test. Reuse break-even values are arithmetic amortization estimates, not separately timed repeated batches.

Decision: this result supports ordinary incremental state maintenance and rejects memoization as the preferred implementation for this tested workload. It does not pass G5 or any other gate. Synthetic diagonal affine dynamics, no energy meter, no real-domain transfer, and no deployment/maintenance accounting remain limitations.


## External benchmark adapter status: PSB2

A bounded-memory PSB2 adapter is now implemented in `research/nra_event/psb2_adapter.py` (commit `31bd48c1570d7c6abb45fa6c6c19174e432ca625`). It streams the random JSONL pool through reservoir sampling, keeps edge cases in training, uses a local seeded RNG, samples train/test without replacement from one pool, atomically caches downloads, and records SHA-256 checksums. Four adapter tests were added in `tests/research/test_nra_event_psb2_adapter.py` (commit `c60bc2c03621748f0fc1ebdd2b37b7c00cbd7438`); the full repository test workflow passed on revision `0d9e1e3`.

The first eight PSB2 tasks are predeclared in `EXTERNAL_BENCHMARK_ADAPTER_PROTOCOL.md`: gcd, fizz-buzz, camel-case, indices-of-substring, leaders, find-pair, mastermind, and bowling. No PSB2 task evaluation has been run yet. The adapter's passing unit tests establish split mechanics only, not task-solving capability, benchmark validity, or any gate pass. Before scoring, confirm dataset licensing/redistribution terms, pin source checksums and task semantics, and implement matched conventional synthesis baselines.
