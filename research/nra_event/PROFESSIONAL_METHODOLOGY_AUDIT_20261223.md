# NRA professional-methodology audit and correction register

Audit date: 2026-12-23  
Scope: source-level review of the current seven-gate evidence, the G1 boundary diagnostic/calibration harness, G2 PSB2 adapter, G6 strict-disjoint sweep, G7 reproduction-manifest validator, and research protocols documented in the evidence ledger. This is a methodology audit, not a new benchmark result. No gate threshold, prior result, or official gate status is changed.

## Executive verdict

The project uses several sound research practices: versioned code, separate train/validation streams in G1, explicit synthetic generators, matched baselines in bounded experiments, multi-seed runs, negative-result reporting, immutable artifact checksums, and CI.

However, the present evidence is not yet equivalent to professional program-synthesis/ML research practice. The most important gaps are:

1. G1's new boundary test is a useful experimental diagnostic, but its HC3 Wald-style p-value is not yet validated for size/coverage under the actual selected-threshold design. Its local quadratic approximation can still be biased for smooth nonlinear functions.
2. G2's current held-out tasks are new pairings of known operators, not unseen primitive families. PSB2 is a sensible external benchmark candidate, but the current adapter alone does not establish a canonical, license-cleared, fully reproducible benchmark evaluation.
3. G4 has several controlled synthetic domains, but not one frozen discovery/reuse mechanism tested under one common protocol across independently sourced domains.
4. G5's existing cost accounting is not yet a complete lifecycle measurement. Python heap is not process RSS and modeled oracle latency is not measured service latency.
5. G6's strict split is a necessary repair, but the current binary sequence universe and eight-symbol horizon remain narrow.
6. G7 validates manifest structure and local artifact integrity; it cannot substitute for a clean-room external reproduction.
7. Statistical uncertainty must be computed at the true independent unit. Tasks nested within seeds, repeated episodes within machines, and multiple bandwidths on the same task must not be treated as independent replications.

This register separates verified source-level findings from recommended experiments. A source audit does not imply that an experiment was run.

## Professional references used

- NeurIPS Paper Checklist: exact reproduction commands/environment, data splits and hyperparameter selection, uncertainty/error bars, compute resources and disclosure of failed/preliminary experiments. https://neurips.cc/public/guides/PaperChecklist
- Helmuth & Kelly, PSB2 (GECCO 2021): 25 program-synthesis benchmark problems, reference implementations and benchmark datasets. Paper: https://arxiv.org/abs/2106.06086. Dataset record: https://zenodo.org/records/5084812
- SyGuS: synthesis from a logical correctness specification and a grammar restricting the allowed implementation space. https://sygus.org/
- Kuchibhotla, Kolassa & Kuffner (2022), Post-Selection Inference: sample splitting, simultaneous inference and conditional selective inference. https://doi.org/10.1146/annurev-statistics-100421-044639
- Calonico, Cattaneo & Titiunik (2014), robust nonparametric confidence intervals for regression-discontinuity designs; robust bias correction and bandwidth sensitivity. https://doi.org/10.3982/ECTA11757
- Demšar (2006), statistical comparisons over multiple datasets; Wilcoxon signed-rank for two algorithms and Friedman/post-hoc comparisons for multiple algorithms across datasets. https://www.jmlr.org/papers/v7/demsar06a.html
- ACM artifact review/badging: artifact availability, functionality and reproducibility are distinct claims. https://www.acm.org/publications/policies/artifact-review-and-badging-current

These references are methodological precedents, not automatic endorsements of NRA's current design. In particular, regression-discontinuity inference is a related technique, not a drop-in theorem for NRA's discovered-gate problem.

## Gate-by-gate findings and correction requirements

### G1 — Primitive discovery and verification

**What is sound**
- Candidate discovery and the new boundary diagnostic use separate training and validation samples.
- The new diagnostic fits separate one-sided local quadratic models, includes the gate coordinate and its square, and uses HC3 covariance.
- Calibration reports each predeclared null family separately, counts abstentions, and includes a joint any-bandwidth false-acceptance measure.
- The diagnostic explicitly marks itself uncalibrated.

**Remaining methodological gaps**
1. HC3 covariance does not by itself guarantee nominal finite-sample type-I error or confidence-interval coverage for this local, selected-candidate problem.
2. The current degrees-of-freedom approximation uses the smaller side's sample count minus a simple parameter count. It requires empirical coverage validation; it is not a proof of a Student-t reference distribution.
3. A local quadratic can approximate a smooth curve imperfectly. Smooth higher-order curvature, gradual transitions, heteroskedasticity, heavy tails, correlated covariates and sparse local support can all distort the jump statistic.
4. Three fixed bandwidths are a useful sensitivity grid, but they do not constitute a principled bandwidth-selection or bias-correction procedure.
5. The current calibration harness is synthetic and tests the complete train-selection/validation-diagnostic pipeline for its registered generators. It does not establish distribution-free control or sensitivity on all true-switch alternatives.
6. The threshold and feature are selected on training data, which is good. The validation sample must remain untouched through all diagnostic design decisions; any tuning after inspecting calibration results requires a fresh confirmatory seed set.

**Required work**
- Treat the present statistic as a diagnostic until calibration is complete.
- Compare the current local quadratic with a predeclared robust-bias-corrected local-polynomial approach and with a held-out predictive comparison against global affine and smooth nonlinear alternatives.
- Add placebo thresholds and smooth nulls with varied curvature/scale, gradual transitions, heavy-tail contamination, heteroskedasticity, feature correlation and local sample imbalance.
- Report type-I error and interval coverage per family, bandwidth and sample size; report availability/abstention and candidate discovery coverage separately.
- Run at least 10,000 independently generated tasks per predeclared null family for the final calibration (current default), then use a separate untouched confirmation seed range.
- Measure true-switch sensitivity across jump magnitude, noise level, threshold, sample size and feature-correlation sweeps. Include an explicitly non-identifiable rho=1 case where exact feature attribution is not a valid success criterion.
- Keep the frozen floors: at least 99% exact correctness and at most 1% false discoveries. A better p-value or diagnostic test alone does not pass G1.

**Status:** failed; no status change.

### G2 — Generalisation and program synthesis

**Verified scope**
- The existing custom DSL experiment holds out pairings while all primitive operators remain represented in training.
- This is bounded compositional generalisation, not open-world primitive discovery.
- The PSB2 adapter uses a local seeded RNG and a reservoir sample to produce non-overlapping random-pool train/test examples; edge examples are assigned to training.
- The adapter records hashes of downloaded files, but computes those hashes locally rather than checking them against a separately pinned, trusted expected-digest manifest.

**Remaining methodological gaps**
1. A held-out combination of known operators does not test transfer to unseen primitive families.
2. The PSB2 adapter's split is a project-defined split. Do not label it the official PSB2 protocol unless it is checked against the benchmark authors' intended data use and reference setup.
3. The Zenodo record describes a 2.1 GB dataset archive; the adapter downloads individual per-problem files from an S3 endpoint. We must pin the exact source/version, record retrieval date, retain file hashes, verify all task files and document any discrepancy against the released archive.
4. The Zenodo record's displayed rights/license metadata must be inspected and recorded before redistributing or embedding data. Do not infer a license from public availability.
5. A single sample split is not enough to establish benchmark robustness. Multiple declared seeds and per-problem results are required.
6. Program synthesis comparisons need task-appropriate baselines and correctness checking. Accuracy on a finite random sample can miss semantic errors; where feasible use exhaustive checking over finite domains or formal constraints/SMT for supported theories.

**Required work**
- Preserve the current nine-operator result as a bounded result.
- Add PSB2 as a secondary external benchmark after provenance/license and reference protocol checks.
- Report all 25 tasks individually, with coverage, unsupported cases, exact-match/correctness, timeout and resource metrics. No cherry-picked subset in the headline.
- Add SyGuS tasks only where NRA's representation can faithfully express the grammar and semantic constraints; report unsupported theories/tasks as coverage failures.
- Add a separate experiment with held-out primitive families. Keep primitive implementations, demonstration budgets, oracle access, search budget and time/memory limits equal across methods.
- Include strong task-appropriate baselines (e.g. enumerative/grammar-guided synthesis, counterexample-guided refinement where applicable, and the benchmark's established reference systems).
- Freeze a benchmark test set before tuning; do not reuse test outcomes to revise the system and then report the same test as confirmatory.
- Record data URL, version, retrieval date, license, per-file SHA-256, preprocessing, split, seed and adapter commit.

**Status:** failed; no status change.

### G3 — Composition

**What is sound**
- The bounded nine-operator, depth-2–5 composition experiment is a valid controlled result within its declared grammar.
- Exact execution comparisons are appropriate for deterministic finite tasks.

**Remaining methodological gaps**
- Finite probe signatures are not global semantic equivalence proofs.
- Syntactic novelty is not semantic novelty: distinct expressions may compute the same function.
- Boundary inputs, degenerate inputs, type constraints, preconditions and invalid programs need explicit coverage.
- Search cost must include candidate executions, cache behaviour, serialization, memory, timeouts and library construction.

**Required work**
- Keep the existing bounded pass and claim exactly that scope.
- Add exhaustive semantic equivalence checks wherever the input domain is finite and tractable.
- Use SMT/SAT or proof-producing verification only for supported operator theories; document solver/version/timeout and return unknown rather than treating timeout as proof.
- Publish operator semantics, type signatures, preconditions, postconditions and hashes.
- Report semantic novelty, not just syntactic novelty; test edge values and held-out input lengths.
- Expand to a second grammar with held-out primitive families as a distinct experiment.

**Status:** passed only within bounded nine-operator DSL; no status change.

### G4 — Cross-domain transfer

**What is sound**
- Temporal intervention, dispatch-policy and FSM tasks provide different controlled synthetic task families.
- Existing equal-supervision FSM control addresses a prior supervision confound.
- The results are useful domain-specific evidence.

**Remaining methodological gaps**
- Two domains use least-squares linear estimation; the FSM experiment uses a different structural-learning family.
- No unchanged end-to-end NRA discovery/reuse mechanism has been shown to transfer across all three.
- All reviewed domains are synthetic; the result is not external validity on real data.
- Domain-specific assumptions and tuning can create hidden per-domain mechanisms.

**Required work**
- Freeze one discovery/reuse algorithm and its hyperparameters before the cross-domain confirmatory run.
- Define a common interface and common accounting protocol; permit only documented data adapters, not domain-specific algorithm rewrites.
- Match demonstrations, labels, oracle queries, compute and tuning budgets.
- Include one externally sourced dataset/benchmark in each of at least three genuinely distinct domains, with provenance and license recorded.
- Use domain-appropriate baselines, independent test generation, and paired seed/task uncertainty.
- Report failures and unsupported domains as failures, not exclusions.

**Status:** open; no status change.

### G5 — End-to-end efficiency

**What is sound**
- The project already measures query counts, local wall time, some Python heap usage and break-even oracle-latency scenarios.
- The existing result correctly exposes that query reduction did not automatically yield a local runtime win.

**Remaining methodological gaps**
- Python heap measurements exclude native allocations and are not peak process RSS.
- Modeled oracle latency is a sensitivity scenario, not a measured service measurement.
- Discovery, setup, library construction, serialization, cache warm-up, reuse, failures and amortization need a common accounting boundary.
- Small timing differences require paired runs, warm-up controls, hardware disclosure and uncertainty estimates.
- Energy is not currently measured.

**Required work**
- Define one end-to-end cost equation before rerunning: discovery + setup + training + selection + serialization + inference/reuse + oracle/network + amortized maintenance.
- Measure wall time, CPU time, peak RSS, bytes serialized, query/oracle count and failures on the same hardware.
- Separate measured latency from modeled latency; report both only with clear labels.
- Run paired randomized execution order, warm-ups and repeated independent tasks; report medians and uncertainty at the independent task/seed level.
- Include multiple workload sizes and reuse counts; calculate the break-even reuse count.
- Record hardware, OS, CPU, memory, Python, numerical libraries, thread counts and background load.
- Measure energy only if a reliable meter/tool is available; otherwise report it as unmeasured.
- Preserve the frozen criterion: at least 10% end-to-end cost reduction with 95% CI lower bound above 5%.

**Status:** failed; no status change.

### G6 — Robustness and unseen inputs

**What is sound**
- The new strict-disjoint split creates unique train and test sequences and checks the sequence-space capacity.
- The original IID-with-replacement benchmark remains unchanged, preserving historical comparability.
- The new sweep aggregates per-seed task medians instead of pooling all tasks across seeds.

**Remaining methodological gaps**
- Binary sequences of length eight have only 256 possible inputs; the strict split consumes a substantial portion of this finite space.
- Same-horizon unseen inputs do not test longer-horizon extrapolation.
- Four/eight-state deterministic Mealy machines remain a narrow synthetic family.
- Training-only noise with clean test labels tests denoising/recovery under a specific corruption model, not arbitrary deployment noise.
- Tie handling, rejected fits and undefined predictions require explicit sensitivity/reporting.

**Required work**
- Complete and inspect the existing strict-disjoint sweep before drawing conclusions.
- Add longer sequence lengths (e.g. 12 and 16) and larger alphabets/state spaces where computationally feasible.
- Add held-out machine-generation families and longer-horizon tests as separate predeclared regimes.
- Include noisy test observations, missing events, burst corruption and distribution shifts as separate stress conditions.
- Compare tie-abstention, deterministic tie resolution and randomized tie resolution.
- Report exact sequence accuracy, event accuracy, event coverage, rejected/undefined fits and model size.
- Compute uncertainty across independent machines/seeds; do not treat sequence rows from the same machine as independent replications.
- Retain the frozen robustness floor of at least 80% clean-condition advantage under stress.

**Status:** failed; no status change.

### G7 — Independent reproduction

**What is sound**
- The validator checks code/generator commit hashes, dataset provenance fields, seeds, split metadata, environment metadata, artifact existence, SHA-256 integrity and path traversal/symlink escapes.
- The manifest is a useful reproducibility control.

**Remaining methodological gaps**
- A schema-valid manifest does not prove that commands recreate the result.
- A locally computed artifact checksum proves consistency with the manifest, not authenticity against an independently published trusted digest.
- Environment metadata is not a complete lock: container image, package lock, BLAS threading, native libraries, CPU model/load and platform differences matter.
- Internal CI is not independent reproduction.

**Required work**
- Supply a clean-room script that creates the environment, verifies data hashes, runs each experiment and validates outputs.
- Pin package lockfiles, container image digest where possible, thread settings and exact commands.
- Publish raw artifacts, expected checksums and a machine-readable result comparator.
- Ask an independent researcher/group to reproduce at least the headline results without editing the method.
- Predefine acceptable metric differences and explain sources of nondeterminism.
- Preserve all failures, missing outputs and environment deviations.

**Status:** open; external independent reproduction not achieved.

## Statistical analysis protocol to standardize across gates

1. Define the independent experimental unit before collecting data (e.g. generated machine, task family, seed cluster). Repeated examples within one task are not independent replications.
2. For matched algorithm comparisons, preserve pairing and report paired effect sizes and confidence intervals.
3. For tasks nested within seeds or machines, use a cluster-aware bootstrap or a hierarchical model that resamples the independent clusters, not individual rows.
4. For multiple independent benchmark datasets, use dataset-level comparisons; Wilcoxon signed-rank is a reasonable two-method option and Friedman with appropriate post-hoc correction a multi-method option when assumptions/design fit. Do not apply these tests to arbitrary rows from one synthetic generator.
5. Report raw denominators, missing/abstained/failed counts, effect sizes, confidence intervals and practical thresholds.
6. Control multiplicity when many gates, metrics, bandwidths or hyperparameter variants are tested. Keep confirmatory endpoints predeclared; label exploratory analyses.
7. Distinguish bootstrap repetitions from independent samples. Ten thousand bootstrap resamples do not create ten thousand independent experiments.
8. Report seed-level results and uncertainty, not only pooled point estimates.
9. Freeze the test set and analysis plan before confirmatory runs. If test results influence code or thresholds, obtain new untouched confirmation data.
10. Publish negative results and the compute spent on failed/preliminary experiments.

## Dataset and benchmark acceptance checklist

Before a dataset is used in a gate-critical experiment, record and verify:

- Original citation, canonical URL, version, retrieval date and maintainer.
- Explicit license and permitted use; public download is not itself a license.
- Raw archive/file SHA-256 against an independently trusted release digest when available.
- Generator or collection provenance and all transformations.
- Exact sample counts, class/target distributions, missingness and duplicate policy.
- Group/time/entity separation where leakage is possible.
- Train/validation/test split algorithm, seed and overlap tests.
- Feature/label semantics and known limitations.
- Baseline implementations and their versions.
- Frozen metrics, thresholds, exclusions and stopping rules.
- Reproduction command, environment lock and raw artifact path.

## Execution order

1. Finish pending CI for PRs #54–#57 and fix any confirmed code/test failures.
2. Complete G1 calibration smoke tests, then the full 10,000-task-per-family calibration; separately evaluate true-switch sensitivity.
3. Verify PSB2 provenance, license, canonical data files and adapter split semantics before running any large benchmark.
4. Build G2's all-task benchmark matrix and unseen-primitive-family experiment.
5. Freeze the common G4 discovery/reuse mechanism and matched protocol.
6. Extend G5 lifecycle accounting before the next cost claim.
7. Finish G6 strict-disjoint results, then expand sequence/state complexity.
8. Turn G7 manifest into a clean-room reproduction package and seek an external reproducer.

Parallelize independent work, but do not use shared confirmation data for method tuning. Do not merge any PR without explicit authorization.

## Gate status and acceptance thresholds

This audit changes no official status:

- G1 failed: >=99% exact correctness and <=1% false discoveries not established.
- G2 failed: >=95% on 200 unseen tasks not established.
- G3 passed only within bounded nine-operator DSL.
- G4 open: at least three independent domains with one common mechanism not established.
- G5 failed: >=10% end-to-end cost reduction with 95% CI lower bound >5% not established.
- G6 failed: >=80% clean-condition advantage retention under stress not established.
- G7 open: independent reproduction not established.

Overall remains 1/7 passed.

## Final conclusion

The existing research approach is directionally sound but incomplete. The most urgent scientific corrections are G1 inference calibration and G2 external/unseen-primitive evaluation. The most urgent protocol corrections are independent-unit uncertainty, full lifecycle cost measurement, and external reproduction. The current synthetic results remain useful and should be preserved, but their claims must stay within their demonstrated scope.


## PSB2 source-verification addendum (2026-12-23)

The canonical Zenodo record identifies PSB2 dataset version 1.0.1, describes 25 problem directories, says each problem has hand-selected edge cases plus one million random cases, and gives the archive size as 2.1 GB. Its indexed record displays a “Rights / License” heading but no explicit license value. The separate `psb2-python` package page identifies EPL-2.0 for the package and accompanying materials; that package license must not be silently treated as the dataset archive's license. Until the dataset rights are clarified from the dataset publisher/maintainer, keep the benchmark as a provenance candidate, do not redistribute or embed the dataset, and record the unresolved license as a blocker rather than guessing.

The PSB2 authors' own guidance says the edge cases are included in training, random cases are sampled for training and a larger random set is held out for testing. Their published discussion also recommends success rate as the primary synthesis metric: a run succeeds only when the candidate passes every training and test case. Therefore, any NRA adapter split should be labelled as a project-defined protocol unless it follows and documents that setup; report all 25 problems, all-run success, and exact test-set correctness rather than presenting partial random-sample accuracy as canonical PSB2 success.

Sources checked: https://zenodo.org/records/5084812 ; https://github.com/thelmuth/psb2-python ; https://cs.hamilton.edu/~thelmuth/PSB2/PSB2.html ; Helmuth & Kelly, PSB2 paper, https://doi.org/10.1145/3449639.3459285 .


## G5 benchmark instrumentation note (2026-12-23)

A direct source inspection of `research/nra_event/benchmark_active_version_space.py` confirms two concrete accounting limits in the current implementation:

- Policies are executed in a fixed tuple order (`active`, `fixed`, `behavior_uniform`, `mdl_behavior`) for every task. The current timer therefore does not randomize or counterbalance policy order; warm-up and order effects remain possible.
- The per-policy wall/CPU timer starts immediately before `synthesize_by_version_space_queries` and stops after held-out program evaluation. Task construction, input generation, oracle demonstration generation, and any external oracle/network service are outside the timed interval. This is a synthesis-plus-held-out-evaluation interval, not the full discovery-to-reuse lifecycle.

Accordingly, retain the existing timings under their measured scope, but do not call them full lifecycle cost. A confirmatory G5 rerun should randomize/counterbalance policy order, define the lifecycle boundary before timing, and separately report synthesis-only, held-out evaluation, setup/data/oracle costs, and end-to-end totals. The frozen G5 threshold remains unchanged.


## G3, G4, G6 and G7 additional source-level checks (2026-12-23)

### G3 — semantic identity is still observational

The bounded composition result is valid only for the declared nine-operator grammar and test protocol. A finite signature on a finite probe set establishes equality only on those probes. It cannot establish extensional equivalence over the full input domain unless the operator semantics and domain permit exhaustive evaluation or a sound decision procedure. Future reports must distinguish (a) equality on training examples, (b) equality on held-out probes, and (c) proven semantic equivalence. Do not describe (a) or (b) as a proof of (c). The existing bounded G3 pass is not upgraded by this audit.

### G4 — the first composition comparison was supervision-confounded

The source for `benchmark_stateful_composition.py` explicitly says the compositional route receives intermediate-symbol supervision for each component while the direct route receives only end-to-end traces. The script reports episode counts and timing but correctly warns that these supervision budgets are not information-equivalent. Therefore, its original accuracy comparison cannot support an unqualified compositional-learning advantage. The later equal-supervision FSM control is the appropriate corrective evidence for that task family; it remains synthetic and does not establish one unchanged mechanism across three independent domains. Keep G4 open.

### G6 — strict disjointness is necessary but not sufficient

For binary inputs of length 8, the entire sequence space contains only 256 distinct sequences. The existing 64-train/100-test protocol can be disjoint, but it samples from a small finite universe and cannot support broad claims about long-horizon generalization. The additional horizon-12 and horizon-16 runs expand the sequence spaces to 4,096 and 65,536 respectively. They are useful stress tests, not automatic evidence of distribution-shift robustness: report state count, alphabet size, sequence length, exact overlap, task/seed unit, and performance by each condition. A zero-overlap assertion verifies split integrity, not robustness by itself.

### G7 — reproducibility manifest is a guardrail, not reproduction

The manifest validator can reject malformed provenance and artifact records, but passing it proves only that a submitted manifest satisfies its schema and integrity checks. It does not verify that the scientific result is correct, that the environment is truly clean-room, or that an independent group reproduced it. A qualifying G7 package still needs immutable source and data identifiers, executable commands, complete environment capture (including BLAS/thread settings and native dependencies), raw outputs and checksums, and an independent rerun with predeclared tolerances. No independent reproduction is claimed here.

These are source-level methodological findings, not new benchmark results. Frozen thresholds and gate status are unchanged.


## G1 bounded calibration smoke result (2026-12-23)

Inspected the uploaded artifact `nra-g1-null-calibration-smoke.json` from workflow run 51364618292 (artifact SHA-256: `b7578aa1f95e5fc40054ad6720dfbbc3cef5d9a70277837db51f24c188415755`). The pull-request smoke run completed successfully, but the workflow explicitly skipped the full predeclared null calibration. It evaluated 20 tasks per null family, train size 200, independent validation size 1,000, alpha 0.05, and bandwidths 0.25/0.35/0.50.

The smoke artifact records:

- Smooth gradual transition: 1/20 false accepts (5.0% all-task rate; Wilson 95% CI 0.89–23.61%); conditional on a candidate being available, 1/5 (20.0%).
- Heteroskedastic context: 2/20 false accepts (10.0%; Wilson 95% CI 2.79–30.10%); conditional on diagnostic availability, 2/15 (13.33%).
- Smooth nonlinear: 0/20; upper Wilson bound 16.11%.
- Correlated heteroskedastic context: 0/20; upper Wilson bound 16.11%.
- Heavy-tailed sparse-affine: 0/20; upper Wilson bound 16.11%.
- High-dimensional smooth null: 0/20; upper Wilson bound 16.11%.
- Homoskedastic sparse-affine: 0/20; diagnostic available on only 1/20 tasks at bandwidths 0.35 and 0.50, so the conditional interval is extremely wide.

These are low-power smoke results, not stable type-I estimates. The 5% and 10% observed rates in two null families are warning signals against treating the diagnostic as calibrated; the many abstentions also mean conditional-on-availability rates and all-task rates must both be reported. A successful CI job only confirms the smoke command and artifact upload completed. It does not satisfy the G1 <=1% false-discovery floor. The 10,000-task-per-family calibration remains unrun, and true-switch sensitivity remains separately below the frozen 99% requirement (551/600 = 91.83%). G1 remains failed.


## G5 instrumentation follow-up (PR #59, 2026-12-23)

A separate draft implementation PR (#59) now randomizes the four policy execution orders per task using a separate deterministic RNG stream, records the exact order and per-policy execution counts, times shared task construction separately, and reports its equal amortized share in each policy's wall/CPU totals. Regression tests check that the order varies across tasks and is reproducible for a fixed seed. This reduces fixed-order bias and makes shared setup visible.

Remaining omissions are explicit: external oracle/network latency, process startup, environment setup, and library learning/maintenance remain outside the timed boundary. Therefore this is improved measurement instrumentation, not a complete discovery-to-reuse lifecycle cost and not a new G5 result. CI is pending; no G5 status change is claimed.

## 2026-12-25 follow-up — corrections from live artifact and provenance review

### PSB2 dataset license is now explicit

The current Zenodo PSB2 record (https://zenodo.org/records/5084812), version 1.0.1, now displays MIT License under Rights (record lines 173–178). This supersedes the earlier statement that the dataset record had no visible license value. Do not confuse this dataset-level declaration with the separate EPL-2.0 license of the optional psb2-python sampling library (https://github.com/thelmuth/psb2-python). The adapter does not import that library. Preserve the MIT copyright/permission notice when copying or redistributing covered material.

The PSB2 record describes 25 problem categories, each with edge cases and one million random cases. The authors' recommended split uses every edge case in training, randomly sampled additional training cases, and a larger unseen random test set. The paper's reported setup uses 200 training examples including edge cases, 2,000 unseen test examples, and a fixed 60-million program-execution budget. Sources: dataset record https://zenodo.org/records/5084812, PSB2 website https://cs.hamilton.edu/~thelmuth/PSB2/PSB2.html, GECCO 2021 paper https://doi.org/10.1145/3449639.3459285.

PR #55 adapter updates record dataset version/license/DOI and now reject a training budget smaller than the edge set instead of randomly dropping required edge cases. This corrects a mismatch with the authors' recommended protocol. The adapter's hashes still need to be recorded for every actual downloaded edge/random file. No PSB2 experiment has yet run, so this does not pass G2.

### G1 — current smoke still does not calibrate the gate

Current PR #56 head's run 51703989228 / artifact 17817226260 has 20 tasks/family only. With the Bonferroni per-bandwidth alpha set to .003333, false accepts remain 1/20 in smooth gradual transition and 1/20 in heteroskedastic context; other five families show 0/20. These are wide-interval smoke results, not a ≤1% calibration. The full 10,000-task/family workflow requires manual dispatch, and no workflow-dispatch action is exposed by the connected GitHub integration. G1 remains failed.

### G2 — signed-zero demonstration boundary

Run 51703920525 / artifact 17817847955 shows positive-only demonstrations give 100% accuracy on positive held-out GCD cases but only 50.61% on signed-zero boundary cases (2,561/5,060; Wilson 95% CI 49.24–51.99%). Adding signed-zero demonstrations gives 5,060/5,060 boundary accuracy. This is one synthetic bounded-loop task and not PSB2 or 200 unseen tasks. It confirms that demonstration coverage must include semantic boundaries.

### G6 — paired noise test finds no positive clean advantage

Draft PR #64 run 51704142831 / artifact 17815987211 contains 1,200 paired tasks over ten seeds, two state sizes, three budgets and three training-label noise rates. Train/test sequences are disjoint. The NRA state-merging candidate has negative clean exact-rate advantage versus EDSM in all six state/budget groups (−0.07 to −9.27 percentage points). All 18 retention summaries fail the positive-clean-advantage prerequisite; the retention ratio is undefined. The original bootstrap valid-draw fraction is only 0–3.72%, so conditional intervals from the few positive-denominator resamples must not be presented as unconditional 95% intervals. PR #64 now corrects this reporting behavior and adds a regression test; those code changes are not new performance evidence.

This strengthens the negative evidence: under this synthetic protocol, the candidate has no clean-condition advantage to retain and both learners become largely invalid under output-label corruption (293/1,200 valid at 1%, 22/1,200 at 5%, 0/1,200 at 10%). G6 remains failed. Broader robustness still requires other stress mechanisms and independent generators.

### Current scientific status

G3 remains bounded to the supplied nine-operator DSL. G1, G2, G5 and G6 remain failed; G4 and G7 remain open. Current-head CI success does not change these decisions. The G5 multi-depth artifact still shows only 0.14–1.06% end-to-end wall savings, below the frozen 10% point floor. No PR was merged.

## 2026-12-25 additional source/artifact audit

### Structural robustness artifact must not be treated as leakage-safe

Run 51703920525, artifact 17817940012, has ZIP SHA-256 6e149267ce9725e36382a0c926cff71acfcf96287bea5dda7cfb639e8e40844b and raw JSON SHA-256 c5e641ec85c68ace3f5ea8b907149b393e05cefe3e7e29dc360e1c0a99a8e0a7. The JSON contains a literal backslash-n suffix after the closing object; stripping those two suffix bytes yields a parseable payload, but the original artifact is malformed JSON. More importantly, the source sampled training and held-out sequences independently with replacement and did not report overlap. It therefore cannot support an unseen-sequence robustness claim.

The source is being corrected on PR #39: emit a real newline; sample unique/disjoint input sequences; report overlap and unique counts; and record learner abstentions as explicit zero-score failures instead of omitting them from aggregates. The old artifact is retained as historical evidence and must not be silently rewritten. A fresh corrected run is required before interpreting the new protocol.

### Corrected G6 noise artifact confirms no pass

PR #64 corrected-head run 51711226414 produced artifact 17819243372 (ZIP SHA-256 a14f8f7aacc9caae80f53249df4bc7c321cda59bfa5712bf3fd45a04a499d5c6; JSON SHA-256 92ca2b196e619e11c12b557ba8ca135e2f288f8148433dbd1612f2ef385010e5). The primary retention interval is now null whenever clean advantage is non-positive or fewer than 95% of bootstrap draws have a positive denominator. All 18 groups still fail; candidate clean advantage remains negative in all six state/budget groups. This is an output-reporting correction only.

### PSB2 adapter test follow-up

The PR #55 adapter change intentionally rejects n_train smaller than the edge-case set. One old test still expected partial edge selection and failed; that fixture has now been updated to test the new all-edge rule, while the explicit reject-too-small test remains. Rerun CI is pending.
