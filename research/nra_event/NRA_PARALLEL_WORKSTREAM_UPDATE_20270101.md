# NRA parallel workstream update — 2027-01-01 (second pass)

## G1 — abstention-aware aggregation correction

Commit `cd6cf7ab12d63ee979fb98ec614dcb546e86d6c3` changes the 210-shard alternative-null aggregator to report seed-cluster bootstrap intervals for:
- independent-verifier false acceptance among tested proposals;
- false acceptance among all requested tasks (abstention-aware denominator);
- independent verification coverage.

The test was extended in commit `fa3bf3c4265718d96e3eb82c978add660ee91ec5` to assert all three outputs. This matters because a low false-acceptance rate among tested proposals can hide a high abstention rate. The aggregator already reported both pooled denominators; it now reports seed-cluster uncertainty and coverage for the additional denominators too.

The latest push produced:
- alternative-null workflow run `53098113497`;
- general pytest run `53098113507`.

Both were still queued at last inspection; no result artifacts existed yet. The alternative-null workflow showed workload-profile and regression jobs queued; benchmark shards/aggregate had not yet appeared in the returned job list. No G1 scientific conclusion is claimed.

## G2 — PSB2 external benchmark intake

Added `G2_EXTERNAL_BENCHMARK_INTAKE_20270101.md` (commit `5d0a7ae709da6d0a3d06ccb979be85b7c3346964`).

The official PSB2 suite is a credible external source with 25 problem families and edge/random I/O examples. Critical design caution: the million random cases per problem are input/output examples, not a million distinct synthesis tasks. PSB2 therefore cannot honestly be described as 200 unseen task families. The dataset license was not clearly exposed on the retrieved official landing page; the `psb2-python` helper is EPL-2.0, which does not automatically license the dataset. The note recommends a small, predeclared pilot, local streaming reader after terms verification, strict type/edge/stdout semantics, and unsupported-task reporting rather than silently weakening tasks.

## G4 — external transfer protocol

Added `G4_EXTERNAL_DOMAIN_EXTENSION_PROTOCOL.md` on the G4 research branch (commit `28ef56f71b7a5af63afe92a3454995f30a66bb44`). It freezes the unchanged mechanism, adapters, preprocessing, budgets, splits and baselines before external data access. It requires three structurally independent domains, at least two public real-world datasets, zero-shot and equal-budget adaptation, domain-specific baselines, negative controls and cluster-aware intervals. This is a protocol, not an experiment result.

## G5 — full lifecycle cost protocol

Added `G5_FULL_PIPELINE_COST_PROTOCOL.md` on the G5 branch (commit `ea7e67074b7721c11dfafdef78b44aa0146cf722`). It specifies matched whole-system NRA vs conventional baselines; reuse counts 1/10/100/1,000; cold/warm starts; discovery, setup, updates, storage, maintenance, CPU, wall time and RSS; paired cluster intervals; equal quality/coverage; and the unchanged >=10% mean / >5% lower-CI criterion. It explicitly forbids treating tracemalloc as RSS or substituting the prefix-cache microbenchmark for full pipeline accounting.

## Current interpretation

- G1: code correction committed; latest jobs queued; no gate decision.
- G2: external benchmark candidate assessed; no benchmark result or gate decision.
- G4: external-domain experiment protocol committed; bounded synthetic result unchanged.
- G5: full lifecycle protocol committed; bounded prefix-cache result unchanged.
- No thresholds changed, no PR merged, no gate promoted based on documentation or CI alone.


## 2027-01-01 follow-up — statistical semantics, external pilot instrumentation, and CI state

### G1 — do not call a null false-acceptance probability FDR

On PR #85, the aggregator had acquired aliases named `false_discovery_rate_among_proposed`. That terminology was not justified: the numerator was candidates passing an independent verifier and the denominator was candidates proposed. That is a per-proposal false-acceptance probability on known-null controls, not conventional FDR (false discoveries divided by all declared discoveries). It also does not establish whether a candidate is structurally correct on the true-switch family.

Corrected the output names and tests:
- `research/nra_event/aggregate_contextual_alternative_null_shards.py`
- `tests/research/test_nra_event_aggregate_contextual_alternative_null_shards.py`
- Latest commits: `3f3ea9865bccaf908744a5df1fdf217a3740e138` and `386c02913c6da1f96161ccf48679227f6282320e`.
- The known-null aggregate now calls the measure false-acceptance rate among proposed candidates. No FDR aliases remain in that summary. The true-switch family is excluded from the null-only summary.

This is a statistical-semantics correction, not a better measured result. The 210-shard experiment still has not produced inspectable output. Latest observed runs: alternative-null audit `53102007323`; pytest `53102007322`. Both queued at inspection.

### G2 — PSB2 license uncertainty and whole-pilot timing

The official Zenodo landing page confirms PSB2 version 1.0.1, the 25 problem families, and the edge/random dataset protocol, but the retrieved Rights/License section did not expose a license value. The code and PR description had incorrectly asserted MIT. Corrected this:
- `PSB2_DATASET_LICENSE = "UNVERIFIED"` in `research/nra_event/psb2_adapter.py`.
- Adapter regression test now asserts the unverified state.
- PR #100 description explicitly separates the dataset's unknown license from the optional `psb2-python` helper's EPL-2.0 license.
- Commits: `601c58d8af3bdec88d8856e6878c19be5ee3979a`, `8f165b14a2e5d3cc50ee7a5494accff938861e21`.

The GCD pilot now records synthesis-discovery cost, synthesized-program held-out evaluation wall/CPU time and peak Python allocation, plus the same measurements for specialized `math.gcd` as an explicitly labelled lower-bound reference (not a like-for-like general synthesis competitor). Tests assert the new fields and license status.
- Latest commits: `ef3f5b0fc89c54b811e1450858881d94cb50b105`, `a6aae66ca4d689283e64c78c19655f7d7e727bb0`, `54aec7cfb6d47dfeba2b447324b14f1bb8a7db23`.
- Latest observed runs: pytest `53102064706`; PSB2 pilot `53102064743`. Both queued. No PSB2 benchmark output exists yet. Do not run/use the dataset until its applicable reuse terms are confirmed.

### G6 and G7 — no new scientific outcome

PR #99 still has a tuning workflow plus a fresh, disjoint 30-seed confirmatory stage gated on a predeclared tuning candidate. The tuning selection source was inspected: it requires positive clean advantage and complete matched-budget retention intervals, then nominates the configuration with the best worst-stress lower bound. The frozen 80% retention requirement is unchanged. Runs `53101473406` and `53101473416` remained queued; no tuning or confirmatory artifact was available.

PR #91 remains a provenance/reproduction handoff, not independent reproduction. The prior G6 matched-budget stress result remains a negative result; no external group has reproduced it. Run `53098748870` remained queued.

### Current state and guardrails

- PRs #85, #99, #100 and #91 are still open, draft, unmerged, and mergeable at the latest metadata check.
- No workflow job inspected in this pass had completed; queued/pending jobs are not test passes.
- No scientific gate is promoted. No acceptance threshold or protocol floor was changed.
- The 3/7 bounded milestone scoreboard remains distinct from strict end-to-end gate acceptance; the bounded G3/G4/G5 claims are not broadened by these changes.


## Existing-tool reuse pass — 2027-01-01

This pass follows a reuse-first rule: inspect mature existing tools, validate their fit and constraints, integrate when justified, and do not add dependencies just to appear modern.

### Integrated: SciPy for Student-t inference (G1)

The independent verifier contained a hand-written regularized incomplete-beta continued-fraction implementation solely to calculate two-sided Student-t probabilities. That is established numerical/statistical functionality and should not be maintained as custom NRA code.

Replaced the custom beta implementation with `scipy.stats.t.sf`, retaining the verifier's explicit input validation, Welch-Satterthwaite degrees of freedom, zero-variance abstention, overflow handling, JSON-safe outputs, and existing public helper signature. The seeded reference-grid test now requires SciPy rather than silently skipping it.

Pinned `scipy==1.16.3` in the CI test environments only; it supports the repository's Python 3.11 and 3.12 test interpreters and the current NumPy 2.4.x range. It was not added to production `requirements.txt`, so the application does not acquire an unrelated runtime dependency. SciPy is an established open-source scientific-computing library; this is reuse of a validated distribution implementation, not a change to the statistical test or its alpha threshold.

Files/commits:
- `research/nra_event/contextual_mean_verification.py` — `68362ceff11154abbdc8da09fae1accc20e5c833`
- `tests/research/test_nra_event_contextual_mean_verification.py` — `b90bed4fbffba88aa0e29a2c8ea1ad0a03b5bbcb`
- `.github/workflows/tests.yml` — `69edb18a711bc4c98cb7b9be661cba7cfa4fe6c9`
- `.github/workflows/nra-g1-alternative-null-audit.yml` — `8f39b365a2db2fb09d4e7d3af5ce0def6df1670d`, then `308d75205f044063e8ee882c4098caf4224ebff1` to include the verifier regression test in the focused G1 job.

### Evaluated and deliberately not integrated

| Existing tool | Fit to NRA | Decision |
|---|---|---|
| SciPy `stats.t.sf` | Exact replacement for custom Student-t tail calculation | Integrated above. |
| SciPy `stats.false_discovery_control` | Appropriate for batch-adjusting a complete family of valid candidate p-values; BY can handle arbitrary dependence conservatively | Next G1 candidate, but not yet integrated: current shard output stores counts, not candidate-level p-values or complete truth labels. First preserve task-level evidence and define the correction family; do not fabricate FDR from acceptance counts. |
| Statsmodels | Mature statistical modelling and multiple-testing library | Not added: SciPy already provides the needed distribution function and FDR adjustment; duplicating statistical dependencies is unnecessary. |
| PSB `program-synthesis-benchmarks` reader | Newer Parquet-oriented PSB1/PSB2 reader with schema metadata | Not adopted yet: its own README says it has no official release and should be used at one's own risk; its documented data path also remains JSONL while Parquet hosting is in progress. Current adapter already streams JSONL, preserves all edge cases, deduplicates with disk-backed SQLite, uses a single seeded disjoint reservoir sample, and records source hashes. Replacing it now would add risk without a demonstrated gain. |
| `psb2-python` | Existing PSB2 helper | Not adopted: its documented sampling path uses process-global randomness and independent train/test sampling; that conflicts with this pilot's strict disjointness requirement. |
| DreamCoder (`ellisk42/ec`) | Highly relevant research comparator: learns a reusable program library from solved tasks and uses a learned search policy | Not installed in the core environment: its historical pinned stack includes NumPy 1.16, SciPy 1.3, PyTorch 1.1 and other 2019-era dependencies. It deserves a separate pinned/isolated baseline adapter, not a blind dependency merge into the current Python 3.11/3.12 project. |
| MAPIE | Conformal prediction and risk-control tooling | Not integrated into G6 yet: the current benchmark evaluates denoising advantage retention under specified corruptions, not calibrated prediction sets. First establish a valid score, calibration split, exchangeability assumptions and target risk; otherwise MAPIE would be methodologically decorative. |
| MLflow | Experiment tracking and model registry | Not added: the current research uses GitHub Actions, immutable commit references, raw JSON artifacts and explicit hashes. A tracking server and its dependencies do not currently solve a demonstrated provenance gap. |

### Next concrete reuse actions

1. G1: extend shard outputs to preserve every proposed candidate's raw validation p-value, task identifier, seed, family and ground-truth status. Then use SciPy's `false_discovery_control(method="by")` as an additional predeclared batch diagnostic alongside the unadjusted alpha=0.05 results. The correction family and q-level must be fixed before rerunning; no existing threshold is changed.
2. G2: after dataset reuse terms are verified, evaluate at least one independent program-synthesis baseline. DreamCoder is conceptually relevant to reusable-library discovery, but its environment must be isolated and its DSL/task mapping made explicit. Do not claim it is a plug-in PSB2 solver.
3. G6: evaluate MAPIE only if the denoiser exposes a meaningful calibrated uncertainty score and a genuinely separate calibration set; otherwise keep the current direct stress-retention estimand.
4. Keep GitHub Actions artifacts and raw hashes as the source of truth unless experiment scale demonstrates that a dedicated tracking service materially improves auditability.

### CI status at this checkpoint

The latest observed general test run `53103208077` was cancelled by the workflow's same-ref concurrency policy while rapid sequential commits were being pushed. The G1 audit run `53103197871` had workload-profile and regression jobs queued. Neither is a pass. Re-run/inspect the final-head jobs before relying on the integration.


### G1 follow-through — candidate-level evidence and multiplicity

The verifier now uses SciPy's maintained Student-t survival function (see the earlier reuse pass). I extended that reuse to SciPy's `scipy.stats.false_discovery_control(method="by")` rather than implementing a custom multiple-testing procedure.

The 210-shard protocol now:
- Preserves each finite independent-validation p-value with its task index in the raw per-seed artifact.
- Validates that p-value records match the tested count, task indices are unique and in-range, values are finite in [0,1], and the raw alpha=0.05 acceptance count agrees with the p-values.
- Applies Benjamini–Yekutieli across all finite candidate p-values from all seven generator families and 30 seeds, at a predeclared q=0.01, as an additional test-level multiplicity diagnostic. Unadjusted alpha=0.05 results remain unchanged and separately reported.
- Reports adjusted rejection counts by generator family and strict-null family.

A second taxonomy correction was necessary: `smooth_nonlinear` has a real smooth conditional-mean effect, so it is not a statistical null for the current Welch conditional-mean-difference test. It is a non-switch structural alternative. The strict-null summary now contains only five families: homoskedastic correlated, heteroskedastic independent, heteroskedastic correlated, heavy-tail contamination, and high-dimensional selection. A six-family non-switch summary remains available separately.

Important interpretation boundary: BY's test-level FDR guarantee depends on valid/super-uniform null p-values. It does not repair a misspecified Welch test, establish exact primitive recovery, or prove structural FDR for the abrupt-switch discovery target. The smooth alternative remains a structural-specificity challenge. The q=0.01 diagnostic is additional; original per-test alpha=0.05 and all frozen gate thresholds remain unchanged.

Latest code/test/workflow commits:
- Candidate p-value capture and family taxonomy: `31e569c8ad160eacffc7b2cb566fe2a86802419d`
- SciPy BY aggregation: `faadda9690776acca447659b50d7f5560695f92d`
- Aggregator regression tests: `05b107da59f74df4ad4ea1567743a7ce4be5df81`
- Family taxonomy regression tests: `3019a07456eb32a7a0e3584a4711fa0afcb74c2a`
- All G1 jobs now install pinned SciPy where needed: `c77e6fcffbbcf027d479977890b23d0833525459`

Latest final-head G1 workflow run `53103473147` and general tests run `53103473263` were queued at inspection; the G1 workflow showed regression-tests and workload-profile queued. The 210 shards have not yet run on this new schema. No scientific result or gate pass is claimed.


### G1 follow-up — validation coverage and dependency propagation

Added three more aggregator regressions:
- A complete 2,100-p-value test family with extremely small p-values must produce 2,100 BY rejections, including 1,500 in the five strict-null generator families.
- Missing candidate p-value records must hard-fail.
- Raw alpha=0.05 acceptance counts inconsistent with the stored p-values must hard-fail.

Test commit: `fe024ba9773ef47701880f435c9668263c66a9df`.

Propagated the SciPy dependency to all G1 CI paths that import the verifier indirectly as well as directly:
- `nra-g1-heavy-tail-verifier-audit.yml`: `d38d1f0c85783752a00c4edd43b8314f4822b577`
- `nra-g1-global-abstention-diagnostic.yml`: `23cf0b0f02b9ccf026f86e7cc91476b715016447`
- `nra-g1-exact-mechanism-recovery.yml`: `6a5743e1e044f8a0949fad7bb70e111069ae1143`

The latest PR #85 head is `6a5743e1e044f8a0949fad7bb70e111069ae1143`. The latest observed general pytest job (run `53103599186`, job `164441934019`) was queued after a retry. The 210-shard G1 run `53103599196` still had regression-tests and workload-profile queued; the exact-mechanism workflow run `53103618913` had regression-tests queued. No completed CI pass or new scientific result is claimed.


## 2027-01-01 continuation — four workstreams in parallel

### G1 — null calibration, not just multiple-testing correction

Added per-family empirical null p-value CDF diagnostics at nominal thresholds 0.001, 0.01, 0.025, 0.05, 0.10 and 0.50 for each of the five strict-null families and their combined set. Each threshold reports finite-test count, empirical CDF, empirical-minus-nominal difference, descriptive Wilson interval, and seed-cluster bootstrap interval for the ratio of totals. Zero-test seed clusters remain in bootstrap resampling. These diagnostics do not certify super-uniformity and do not pass G1.

- Aggregator commit: `122a6efe0cb0043cd7011f5ec33e4e3da00fe734`
- Regression tests commit: `d5a3ae86aae18966340a80945cb863b3a541fdcb`
- PR #85 latest head: `d5a3ae86aae18966340a80945cb863b3a541fdcb`
- New final-head G1 run: `53106461028`; general tests: `53106461022`. Both were queued at inspection; no shard artifacts exist yet.

### G2 — block unlicensed data and evaluate reusable baselines

Zenodo's PSB2 record identifies version 1.0.1 and DOI 10.5281/zenodo.5084812, but the retrieved Rights/License section has no license value. The adapter now raises `PermissionError` by default before cache reads or downloads while the dataset license is UNVERIFIED. Unit tests explicitly opt in only for local synthetic fixtures. The Actions data job additionally requires the maintainer-controlled repository variable `PSB2_DATASET_RIGHTS_CONFIRMED=true`; this alone is not a substitute for changing the adapter's recorded rights status after confirmation.

Added `G2_BENCHMARK_REUSE_AND_RIGHTS_AUDIT.md`:
- SyGuS-Org benchmarks: no root LICENSE file found; their own README warns about duplicates/errors.
- Actual research DreamCoder is `ellisk42/ec`, not the unrelated desktop app with the same name. Its source includes a MIT text file but the copyright-holder line points to Google LLC / AngularJS; this is a licensing-provenance anomaly. It also uses a legacy Python/OCaml/submodule stack. The symbolic-only mode can disable the recognition network, so it remains a candidate for isolated evaluation after license/build checks.
- `shack/synth` is a MIT-licensed, non-neural, Z3-based loop-free CEGIS synthesizer requiring Python >=3.12. It is a possible isolated comparator on a compatible loop-free subset, not a substitute for GCD or a library-learning baseline.

No external dataset was downloaded and no third-party dependency was added to NRA.

- Adapter guard commit: `c1159bdd46c6a61a95071a876f4bbb158a68e4a5`
- Local-fixture / fail-closed tests: `0911fea4d6fcc59d8970a742e25be3c1ca32fd12`
- Workflow rights gate: `e60530e51f08a4cc56334f40668fe188a3f1ed8c`
- Baseline/rights audit: `e5ce56282302e1dbf7b363588dfd5570f2116a46`
- PR #100 latest head: `e5ce56282302e1dbf7b363588dfd5570f2116a46`
- New G2 workflow run: `53106432590` (regression queued; PSB2 data job correctly absent because the rights variable is not enabled); general tests: `53106432597` (queued).

### G6 — bind confirmation to exact tuning evidence

The disjoint confirmatory benchmark now accepts and validates the tuning artifact's SHA-256, and stores it in its protocol. The workflow computes the hash from the raw tuning JSON, exports it as a job output, and passes it into the 30-seed confirmatory run. This binds the selected denoiser/context/prior configuration to the exact tuning result that nominated it. Tuning seeds remain 20261231–20270109 (ten seeds); confirmatory seeds remain 20270110–20270208 (30 seeds), with no overlap.

- Benchmark commit: `6c38ce77a873a63dc7477c3795fee820e4a73433`
- Workflow commit: `1097559dd077e062712eb2981c90000a2a46d47f`
- PR #99 latest head: `1097559dd077e062712eb2981c90000a2a46d47f`
- New G6 run: `53106522342`; general tests: `53106522363`. Regression jobs were queued; no tuning or confirmatory artifacts exist yet.

### G7 — harden metric artifact comparison

The comparator now rejects duplicate JSON keys in raw metric artifacts, malformed JSON Pointer escapes, non-canonical array indices, and negative reference values for relative-tolerance comparison. The ±20% relative rule is restricted to positive-scale metrics; signed or near-zero metrics require a separately preregistered absolute/normalized tolerance. Independence remains explicitly unauthenticated by code.

- Comparator commit: `18487c7b0cf560aa3b0c65566b76751de52bb13a`
- Regression tests commit: `f365f392f553f20b2cef8ee852cab6c9f59fbc53`
- Pinned G7 pytest environment: `10ebf3777c50860c9b8e21d44adc902ed711982f`
- PR #91 latest head: `10ebf3777c50860c9b8e21d44adc902ed711982f`
- New G7 workflow run: `53106561087`; general tests: `53106561045`. Both were queued at inspection.

### Shared status and interpretation

All four PRs remain open, draft, mergeable and unmerged. No frozen gate threshold changed. GitHub Actions jobs remained queued at the last inspection; queued is not passed. No new scientific gate result is claimed. G1's 210-shard experiment, G2's rights-cleared external benchmark and compatible baseline, G6's tuning plus disjoint confirmation, and G7's genuinely unaffiliated external execution remain outstanding.


### G2 reuse audit — upstream sources pinned

Pinned the reviewed upstream source revisions in `G2_BENCHMARK_REUSE_AND_RIGHTS_AUDIT.md` so future baseline evaluation does not silently drift with default branches:
- SyGuS-Org/benchmarks: `13c8deb68a873635879c9a69bc78caebd340f646`
- DreamCoder `ellisk42/ec`: `cb0e63f5c33cd2de360b791038b0f5272750270e`
- `shack/synth`: `556b529433d0f4b73c9cd5c05671528fa48458ed`
- Audit document commit: `d04f3b956b170e2992538e181288890708ba94a9`

The G2 general test workflow's first attempt was cancelled during rapid sequential pushes; the explicit retry was also cancelled. The G2 PR's data-pilot job remains gated off by the unset rights-confirmation variable. No dataset download or pilot execution occurred.


## 2027-01-01 follow-up — live CI recheck and `shack/synth` source-level compatibility

### Live repository state
At this inspection:
- PR #85: open, draft, mergeable, unmerged; head `d5a3ae86aae18966340a80945cb863b3a541fdcb`.
- PR #100: open, draft, mergeable, unmerged; head advanced to `a0aed49f28768f145717d9c008b0a52a2b669a51`.
- PR #99: open, draft, mergeable, unmerged; head `1097559dd077e062712eb2981c90000a2a46d47f`.
- PR #91: open, draft, mergeable, unmerged; head `10ebf3777c50860c9b8e21d44adc902ed711982f`.

Latest inspected run/job state:
- G1 alternative-null run `53106461028`: regression-tests and workload-profile still queued; no artifacts.
- G1 general tests `53106461022`: pytest still queued; no artifacts.
- G2 alternative-null/PSB2 pilot run `53106432590`: regression still queued; no artifacts. The PSB2 data job remained absent under the rights gate.
- G2 general tests `53106432597`: cancelled. A later test run `53106817462` was pending at the latest commit check.
- G6 tuning run `53106522342`: regression still queued; no artifacts.
- G6 general tests `53106522363`: queued; no artifacts.
- G7 package validation `53106561087`: queued; no artifacts.
- G7 general tests `53106561045`: queued; no artifacts.

Queued, pending, and cancelled jobs are not passes. No raw scientific experiment artifact was available in this inspection. No gate status changes.

### G2 — pinned `shack/synth` source-level spike
Added `G2_SHACK_SYNTH_COMPATIBILITY_SPIKE.md` on PR #100 (commit `a0aed49f28768f145717d9c008b0a52a2b669a51`). Inspected the exact upstream commit `556b529433d0f4b73c9cd5c05671528fa48458ed`, including its MIT license, `Spec`/`Task` API, integer operator library, and CEGIS implementation.

The note records a narrow potential route: encode each shared training demonstration as a separate constraint with a sample-specific precondition and output equality; keep held-out examples out of synthesis; restrict grammar and constants; measure solver, wall/CPU, and resident-memory costs; isolate the external dependency. Absolute value is proposed only as an adapter smoke test, not a G2 benchmark family. GCD is explicitly excluded as the first target because it is a loop-based algorithm and the candidate baseline is loop-free.

**Evidence boundary:** this is source inspection and a compatibility design, not a working adapter or measured result. The next implementation step is a pinned CI smoke test that proves the finite-demonstration encoding under upstream verifier semantics. No third-party dependency has been added to NRA's runtime.

### Gate interpretation
The bounded milestone scoreboard remains 3/7. No gate promotion, threshold change, merge, or independent reproduction is claimed.


### G2 — executable `shack/synth` finite-demonstration smoke added
After the source-level compatibility review, added an isolated adapter spike and a dedicated CI workflow to PR #100:
- `research/nra_event/shack_synth_demo_spike.py` — commit `46dbbf48a3c6a40257d8b0d046b0a5709b21d1ff`.
- `.github/workflows/nra-g2-shack-synth-smoke.yml` — commit `5a2dfaba478a5a4540eba0c0956f4e206227c874`.
- The workflow installs the exact upstream commit `556b529433d0f4b73c9cd5c05671528fa48458ed` in isolated Python 3.12 CI; no dependency is added to NRA's runtime.
- The spike encodes each training I/O pair as its own sample-specific precondition plus output equality, supplies no closed-form absolute-value postcondition, and evaluates seven held-out examples separately using the upstream verifier. It records synthesis wall/CPU time, verifier time, and process peak RSS.
- The only task is an adapter smoke test. It is not an unseen-task benchmark and cannot pass G2.

The new workflow run `53107337878` was queued at the latest inspection; the general test run `53107337791` was pending/queued. No output artifact or successful execution is yet verified. If the pinned package or adapter fails, preserve the failure and diagnose it; do not silently change the upstream pin, grammar, task information, or timeout criteria.


## 2027-01-01 continuation — source audit and G2 smoke correction

### Current PR state (rechecked)
PR #85, #100, #99, and #91 remain open, draft, mergeable, and unmerged. Latest observed heads:
- G1 #85: `d5a3ae86aae18966340a80945cb863b3a541fdcb`
- G2 #100: `2a67c3a0a79b5fa22a8f35b4fe356f37d770bf55`
- G6 #99: `1097559dd077e062712eb2981c90000a2a46d47f`
- G7 #91: `10ebf3777c50860c9b8e21d44adc902ed711982f`

### CI recheck
The inspected G1, G2, G6, and G7 workflow jobs remained queued, with no raw artifacts:
- G1 alternative-null run `53106461028`: both regression-tests and workload-profile queued.
- G2 PSB2 run `53106432590`: regression queued; rights-gated PSB2 data job absent.
- G2 finite-demonstration smoke run `53107337878`: queued; no artifact.
- G6 tuning run `53106522342`: regression queued; no tuning/confirmation artifact.
- G7 package validation run `53106561087`: queued; no reproduction artifact.
- General tests: G1 `53106461022`, G6 `53106522363`, G7 `53106561045` queued; G2 `53106432597` cancelled, and later G2 general test `53107337791` queued.
No run is counted as a pass. No experiment output or gate promotion.

### G1 code-level audit
Reviewed the strict aggregator at current PR head:
- Enforces exact 210-shard coverage (30 seeds × 7 families), protocol equality, duplicate rejection, task/p-value row consistency, and candidate count reconciliation.
- Seed is the bootstrap unit; the ratio-of-totals bootstrap retains zero-test seeds.
- Calibration diagnostics pool finite null p-values within seed clusters and report six predeclared thresholds, descriptive Wilson intervals, and seed-cluster bootstrap intervals.
- The implementation explicitly labels calibration as diagnostic, not certification.
- Methodological boundary remains: empirical CDF checks at six thresholds do not prove full super-uniformity; BY controls multiplicity only if individual p-values are valid. The actual p-value construction and candidate-selection process still need artifact-level scrutiny after the experiment executes.
No change to G1 code or acceptance criteria in this continuation.

### G2 smoke-test correction
The first adapter spike used the target `abs` primitive in the grammar, making the smoke task too trivial as a synthesis demonstration. Corrected it to an increment task with grammar containing only integer addition and an explicit constant 1; the target primitive is no longer available to the synthesizer.

- Corrected source commit: `2a67c3a0a79b5fa22a8f35b4fe356f37d770bf55`.
- Task demonstrations: eight finite input/output pairs; held-out set: seven disjoint inputs.
- Still no closed-form postcondition is supplied; held-out rows are only sent to the verifier after synthesis.
- This is still a single-task compatibility smoke, not a G2 result.
- Source inspection of pinned `shack/synth` confirms the `Spec` constructor's `precond` argument, sample-specific constraint representation, `Problem` function mapping, `LenCegis` default Z3 solver, and upstream verification semantics. The package pins Z3 5.4.1, Tyro 1.0.17, tinysexpr 1.7.1 and Python >=3.12.
- The exact workflow run triggered by the corrected source was not returned by the commit-run lookup at inspection; prior smoke run `53107337878` was still queued. Do not infer execution from the source commit.

The finite-example encoding gives the solver no target equation or hidden postcondition. The only task-specific grammar information is addition and the allowed constant 1, fixed before synthesis. A passing smoke would establish adapter compatibility only.

### G6/G7 evidence boundary
- G6's workflow remains conditional: the 30-seed confirmation only runs if the ten-seed tuning artifact selects an eligible configuration. The artifact hash binds the confirmatory run to exact tuning bytes. No tuning output exists yet.
- G7 validator code and handoff documentation were reviewed. The validator's own output explicitly leaves independence unauthenticated; human verification of the external group's affiliation and execution evidence remains mandatory. No independent group has reproduced the result.

### Status
The bounded milestone scoreboard remains 3/7. No thresholds changed, no PR merged, and no strict gate pass claimed. Work requiring Actions execution or an unaffiliated external researcher cannot be completed by repository edits alone; the outstanding dependencies are explicitly left open rather than fabricated.


## 2027-01-01 completion attempt — blockers and external handoff

### G1/G6/G2/G7 workflow execution
Rechecked the latest available workflow jobs. The five main experiment jobs remained `queued` with no artifacts:
- G1 run `53106461028`: regression-tests and workload-profile queued.
- G2 PSB2 run `53106432590`: regression queued; PSB2 data job remains correctly gated off.
- G2 `shack/synth` smoke run `53107337878`: finite-demonstration-smoke queued.
- G6 run `53106522342`: regression queued; no tuning or confirmation artifact.
- G7 run `53106561087`: reproduction-package queued; no independent reproduction artifact.

The repository is public and the connected GitHub identity has admin/push permissions, but the available GitHub action surface in this session does not expose a workflow-dispatch operation or a supported way to start a queued job. Rerun operations are documented for failed/cancelled jobs, not queued jobs. No queued job was falsely reported as completed.

### G2 — reuse existing internal evidence before adding more experiments
Inspected `ACTIVE_VERSION_SPACE_SYNTHESIS_DESIGN.md`, `BEHAVIORAL_PRIMITIVE_DISCOVERY.md`, and `BEHAVIOR_NORMALIZED_VERSION_SPACE_MULTI_SEED_RESULTS.md` on the G2 branch.

The existing version-space benchmark already contains 200 synthetic composition tasks at each of depths 4 and 5 (10 seeds × 20 tasks), with 4 training examples, 40 query inputs, 16 signature probes, and 100 held-out examples/task. Active selection achieved 200/200 held-out exact tasks at both depths, and reduced mean oracle queries versus fixed order by approximately 28.0% and 28.5%, respectively. These are genuine held-out task instances within one known nine-operator DSL, but they do not independently establish the frozen G2 gate: task-family/domain diversity is limited, the comparison is between query-selection policies rather than an independently implemented conventional synthesis baseline, and complete system-cost accounting is not available. Preserve this result as supporting bounded evidence; do not relabel it as a G2 pass.

The new `shack/synth` smoke remains a separate adapter check. Its latest workflow is queued and has no artifact. PSB2 remains blocked on dataset rights.

### G6 — no eligible confirmation evidence
The tuning workflow is push-triggered and only runs confirmation when the predeclared tuning selector emits an eligible candidate. No tuning artifact exists; therefore no confirmation configuration can currently be justified. Do not manually select a configuration or bypass the selection job.

### G7 — independent handoff prepared
Added `research/nra_event/G7_EXTERNAL_REPRODUCTION_INVITATION.md` to PR #91, commit `3371723ee94be23ce015ab8fb4b192e220a76550`. It gives an invitation text, independence criteria, exact frozen artifact references, six comparison intervals, and the requirement to agree on an absolute/normalized tolerance before seeing the external result. It explicitly says that the invitation is not an independent reproduction.

### What cannot be completed by repository changes alone
- G1 and G6 require GitHub Actions runners to execute queued jobs and produce raw artifacts.
- G2 requires the external smoke to execute, followed by a sufficiently diverse, fair baseline comparison.
- G7 requires a real unaffiliated group to run and submit the experiment. The repository owner must invite/identify that group and later authenticate independence.

No thresholds were changed, no PR was merged, and no gate promotion is claimed. Bounded milestone scoreboard remains 3/7.


## 2027-01-01 follow-up — user continuity request, live CI recheck, and IP disclosure audit

### User direction and collaboration boundary

The user asked that all NRA project context be retained: technologies, tools, concepts, ideas, methods, progress, remaining work, and blockers. This has been saved as a durable project memory; this repository checkpoint remains the detailed technical source of truth. Refresh live GitHub state before future status claims.

The user has no known unaffiliated researcher and is concerned about theft of unpublished work. The user prefers internal technical progress before external disclosure. No email has been sent, no researcher has been contacted, and no new material has been shared. Do not contact anyone or disclose additional unpublished material without renewed explicit approval.

Internal reproduction can be performed and independently audited by the project team/assistant tooling, but it cannot honestly satisfy the unaffiliated external-reproduction requirement of G7.

### Live repository metadata and IP/disclosure first pass

Checked 2027-01-01 using GitHub repository metadata:
- Repository: `MukeshFiroda01/wisdom-ai`
- Visibility: **public**
- Default branch: `main`
- Archived: no
- Connected identity permissions: admin, maintain, push, pull
- Repository size reported by GitHub: 9,444 KB (metadata field; not a complete source/artifact inventory).

The public README describes WISDOM architecture and components, including FastAPI, browser frontend, optional local Windows agent, ChromaDB, SQLite, provider routing, privacy gateway, and NRA-X telemetry shadow. It includes setup instructions and public roadmap/state links. The README's clone URL still uses the former GitHub username; this is stale documentation.

Checked for root `LICENSE`, `LICENSE.md`, `COPYING`, `NOTICE`, `NOTICE.md`, `CITATION.cff`, `SECURITY.md`, and `.github/SECURITY.md`; each returned 404. This is only a selected-path check, not proof that no license/notice exists elsewhere. Absence of a repository license does not itself grant reuse permission or establish ownership/patentability. Public repository contents, branches, PRs and commit history must be treated as disclosed; deleting later does not erase prior clones/forks/history.

The first-pass audit was committed separately:
- Branch: `research/nra-ip-disclosure-audit-20270101`
- File: `research/nra_event/NRA_IP_AND_DISCLOSURE_AUDIT_20270101.md`
- Commit: `5e542c8325c78516c8284a7ece56327fccfdc488`

This is not a complete legal/IP or secret scan. Outstanding: full current-tree and Git-history secret scan; branches/tags/releases/forks/PR artifacts inventory; third-party code/data license review; authorship/contribution evidence; and qualified IP advice before any patent-sensitive disclosure. No license, visibility, history, or existing PR was changed. No external contact was made.

### Live workflow recheck

Rechecked the four currently tracked workflow runs and their artifacts:
- G1 run `53106461028`: `regression-tests` and `workload-profile` both queued; zero artifacts.
- G2 finite-demonstration smoke run `53107337878`: `finite-demonstration-smoke` queued; zero artifacts.
- G6 tuning run `53106522342`: `regression` queued; zero artifacts.
- G7 reproduction-package run `53106561087`: `reproduction-package` queued; zero artifacts.

Queued is not a pass. No new experiment output exists in these four runs. The G2 PSB2 dataset-rights gate remains fail-closed. Do not bypass it.

### Immediate next technical priorities

1. Continue internal reproduction of the archived G6 negative result from its frozen source and artifact, if the exact artifact and source can be retrieved and executed in a clean environment. Record this as internal reproduction only.
2. Recheck the current G1/G2/G6/G7 PR heads and all related workflow runs, not only the four historical run IDs above; inspect artifacts whenever a job completes.
3. Diagnose why Actions jobs remain queued using available repository/workflow metadata. Do not claim to dispatch queued jobs unless an available, supported action can do so.
4. Complete the G1 candidate-level p-value and selection-process audit when raw shards become available; current empirical CDF diagnostics are not a proof of super-uniformity.
5. Keep PSB2 blocked until dataset reuse rights are verified; progress with license-cleared tasks and the isolated shack/synth smoke without pretending a single-task smoke is G2.
6. Preserve the prior G6 negative result; only use the predeclared tuning selector and disjoint confirmation.
7. Keep G7 external independence outstanding. Do not ask for access to the full private/unpublished research roadmap; if external validation becomes acceptable, prepare a minimum frozen reproduction package with written terms first.

### Status boundary

No thresholds changed, no PR merged, no gate promoted, and no external outreach performed. Bounded milestone scoreboard remains 3/7 as previously documented; strict gate completion must be reassessed from fresh experiment evidence, not inferred from this IP audit or queued CI.


### G6 — archived raw artifact recalculated internally

Downloaded the original archived workflow artifact `18278225257` from run `52754011349` and verified:
- ZIP SHA-256: `d169c81934d133af7766fc2cf8aca72c3c4a5d4cf5f190165724ac0f0e1795e2`.
- Extracted JSON SHA-256: `098a4f446220dfc5ed8bda184ca1789e45180b21538b11f9a3b73133ab6209a3` (matches the previously recorded digest).
- Frozen benchmark source at commit `167f6f85f243f96105a4031a4c91e4b957ffdf14`, blob SHA `969c9e91cf41c8b5e3ad841f3eb0c3b9d2f6d24e`.

An independent local recalculation from the raw per-seed JSON verified 30 seeds, 16 tasks/seed, 480 split audit rows, zero train/test input overlap in all rows, 100 held-out sequences/task, and exact reproduction (absolute tolerance 1e-12) of all six 20,000-resample seed-cluster bootstrap summaries and intervals using the frozen source's seed offsets. It also rechecked the supervised output-bit budget arithmetic: primary direct EDSM has 2× the component aggregate output-bit budget; direct-final-only comparator is exactly bit-budget matched.

The recalc confirms the archived negative finding:
- Primary comparator retention lower 95% bounds: 0.023529, 0, 0 at 1%, 5%, 10% noise.
- Bit-budget-matched comparator lower bounds: -0.369565, 0, 0.
- Frozen >=0.80 lower-bound criterion fails at all three stress levels for both comparators.

Durable report: `research/nra_event/G6_INTERNAL_ARTIFACT_RECALCULATION_20270101.md`, commit `90ee7afae4261530267be74ba5e11823345ef907`, branch `research/nra-ip-disclosure-audit-20270101`.

**Boundary:** this is an internal raw-artifact recalculation, not a fresh benchmark rerun or an unaffiliated external reproduction. G6 remains failed for this frozen configuration/protocol; G7 remains unpassed. Next step is a clean-clone rerun from the frozen source with exact environment reconstruction, then per-seed/per-task comparison. No threshold change or tuning of the archived result.


### 2027-01-01 continuation — second G6 artifact analysis and live CI recheck

Re-downloaded archived artifact `18278225257` from run `52754011349` into the current working runtime and independently rechecked the ZIP SHA-256 (`d169c81934d133af7766fc2cf8aca72c3c4a5d4cf5f190165724ac0f0e1795e2`). The archive contains exactly one JSON payload. This validates that the same archived bytes remain available; it is not a new experiment.

A further descriptive seed-level analysis of the existing 30-seed artifact found:
- Primary comparator: clean advantage positive in 30/30 seeds; at 1% noise 19 positive, 10 negative, 1 zero; at 5% noise 3 positive and 27 zero; at 10% noise all 30 zero.
- Output-bit-matched comparator: clean advantage positive in 30/30; at 1% noise 8 positive, 17 negative, 5 zero; at 5% noise 2 positive and 28 zero; at 10% noise all 30 zero.
- These are descriptive sign counts and means, not additional inferential tests. They show the original clean advantage collapses broadly across seeds rather than being explained by a few extreme seeds.

Appended the analysis to `G6_INTERNAL_ARTIFACT_RECALCULATION_20270101.md` in commit `3ba283043e5cb6dd08c5e49f285ad6f554b194f`. No thresholds or protocols changed; no new run was executed.

Live recheck of the four tracked jobs remains unchanged:
- G1 `53106461028`: regression-tests and workload-profile queued; no artifacts.
- G2 `53107337878`: finite-demonstration-smoke queued; no artifacts.
- G6 `53106522342`: regression queued; no artifacts.
- G7 `53106561087`: reproduction-package queued; no artifacts.

PR #85, #100, #99 and #91 remain open, draft, unmerged, with unchanged recorded heads. No supported dispatch action is exposed in the current GitHub connector, and queued jobs cannot be rerun using the failed/cancelled-job rerun action. Do not claim the jobs were started or passed.

Next: inspect repository Actions settings and run metadata for queue cause; reconstruct the exact G6 source/runtime from frozen commit and attempt a local clean environment only if all dependencies/source can be verified. Continue IP inventory (all branches, tags, releases, forks, PR refs/artifacts, full Git history and secret scanning) before any external disclosure. Keep the G6 internal reproduction label distinct from G7 external independence.

## 2027-01-01 continuation — G1 workload evidence, G2 bounded artifact, and Actions queue hygiene

### G1 workload profile recovered and audited

Artifact 18389322782 from workflow run 53094956482 was retrieved and hash-checked. ZIP SHA-256: da68986d2a713e7cdd83efc38506a5a29c1aa30b62b56855cd9c56a8f547a00. Extracted JSON SHA-256: 5265df52aa50a09c394e81c89c3cba5fe07c052f127e3a8325ab8172bbb3a0a6.

The run's regression-tests and workload-profile jobs succeeded. The 210 matrix shards were queued, so no aggregate result exists from that run. Profile parameters: true_switch family, seed 20261231, 500 training rows, 12 dimensions, max support size 2, Python 3.11.18, NumPy 2.4.6. It recorded 816,544 support fits (10,336 size-0; 124,032 size-1; 682,176 size-2), 478 distinct region row counts, and 18.666 seconds. A candidate was accepted. The benchmark and sparse-affine implementation files used by this profile were unchanged between profile head d5a8493bba4bd5cabcf368b0a27d678b86371e3 and current G1 head at that audit 8cf493cccc17feeb959f03f3eda9c59d8a705b80, confirmed by commit comparison. This is one-task workload evidence, not G1 statistical acceptance.

A separate workload note G1_WORKLOAD_PROFILE_AND_CI_QUEUE_AUDIT_20270101.md was added to PR #85 (commit dbaa52531946856194abe488b4f1a571e561924f). It records the search-cost bottleneck, an illustrative capacity projection only, and a numerically safe optimization hypothesis (region sufficient statistics plus rank/conditioning fallback). No algorithm optimization has been implemented yet.

### G2 additional bounded version-space result

Artifact 18389845922 from run 53094951383 (branch research/g5-bounded-prefix-confirmatory-20261227, head e9be7f04449e64710490a4ee792afea417bbd209) was downloaded and hash-checked. ZIP SHA-256: 9e30e222d317d9aa017230c9dd81a412460567c60b55579c13790b6ebd6f977e. Raw JSON SHA-256: d844f685a983696cfc211ead72c95350eea7e608a4d83231528d39e1f79ab908.

This run covered 100 synthetic depth-2 tasks in a known nine-operator DSL, 2 demonstrations/task, query pool 40, 16 signature probes, and 100 held-out examples/task. All four policies had 100/100 held-out exact tasks. Active policy used 0.20 mean oracle queries/task vs 0.26 for fixed order (23.08% fewer) and 28,419 vs 29,209 program evaluations. But end-to-end wall time was 0.4993 ms/task active vs 0.4979 ms/task fixed, so no wall-time improvement was measured; heap profiling was disabled. This is bounded supporting evidence, not G2 and not an end-to-end cost win. Added to G2_BENCHMARK_REUSE_AND_RIGHTS_AUDIT.md on PR #100 (commit 0bd5636907ee213e7617bff4f61d3663164140b8). The broader workflow was still executing later steps when inspected.

### CI queue investigation and corrective workflow configuration

The repository Actions API reports 8,191 historical workflow runs. Recent branch-level run totals: G1 418, G2 77, G6 26, G7 162. Many runs are queued or cancelled because the same PR branches were updated repeatedly; the API does not expose a definitive queue-cause field. A broad nra-research.yml pull-request job also runs a large sequential test/benchmark sequence (56 steps); run 53094951383 had completed steps 1–27 and was on step 28 when inspected. It was left undisturbed.

Added workflow-level concurrency groups with cancel-in-progress to the missing high-churn workflows:
- G1 alternative-null: fa658d86601596313d1f097419f4d170ba73cb32
- G1 heavy-tail: 8cf493cccc17feeb959f03f3eda9c59d8a705b80
- G2 shack-synth smoke: ff89194e89fe63c24ec8d19c1ec1eb39ad252b16
- G2 PSB2 pilot: bbc70d91e8c343cbb3651a370dfc3260ab87bf2a
- G6 selective-denoising audit: 0989cc7e7079929740203102622834863d3281a9
- G7 reproduction validation: 0f9ca57aa4f3f2e284285f3f6300b3fd796e0e94

G1 exact-mechanism and global-abstention workflows already had concurrency groups; shared tests.yml also already had per-ref concurrency. This is CI queue hygiene, not scientific evidence. Historical runs created before the new groups are not retroactively cancelled. No Actions dispatch/cancel API is available through the current connector.

### Latest PR heads and run state after these changes

- PR #85 G1 head dbaa52531946856194abe488b4f1a571e561924f; current workflow/test runs queued. A contextual Welch verification run on prior head 8cf493cccc17feeb959f03f3eda9c59d8a705b80 was in progress. No G1 aggregate.
- PR #100 G2 head 0bd5636907ee213e7617bff4f61d3663164140b8; current smoke, PSB2 pilot, primitive tests and general tests queued/pending. PSB2 remains blocked by unverified dataset rights.
- PR #99 G6 head 0989cc7e7079929740203102622834863d3281a9; tuning and confirmatory workflows queued. No new tuning artifact.
- PR #91 G7 head 0f9ca57aa4f3f2e284285f3f6300b3fd796e0e94; reproduction package validation and tests queued. No unaffiliated external reproduction.

All four PRs remain open, draft, unmerged. No threshold changed, no gate promoted, and no external contact made. The previous G6 artifact recalculation and new G1/G2 artifacts are internal/author-run evidence only.

### Next technical actions

1. Let current Actions runs progress; inspect final-head regression, G1 shard and aggregate artifacts. Avoid further commits unless they fix a demonstrated issue, to reduce queue churn.
2. Prototype G1 region-statistics support fitting on a separate branch, with differential tests against numpy.linalg.lstsq and exact selection/abstention checks before performance claims.
3. For G2, execute the corrected shack/synth smoke and keep PSB2 blocked until rights are resolved; build diverse unseen task families and a fair reusable-library baseline.
4. For G6, inspect the selective tuning artifact once available; only execute disjoint 30-seed confirmation if the frozen selector chooses an eligible candidate.
5. For G7, continue internal package validation and exact clean-clone work; do not label internal execution as unaffiliated independence.
## 2027-01-01 continuation — G6 confirmation workflow activation and latest-head CI

### G6 workflow correction

Inspection of the G6 workflow showed the tuning job was explicitly restricted to push events, while the pull-request event only ran regression. This meant the active PR validation could never produce the tuning artifact needed to evaluate the frozen selector. Removed the push-only condition from the tuning job and removed the push-only condition from confirmatory; confirmation remains strictly conditional on the tuning job's frozen `has_candidate == true` output. The tuning and confirmation seed sets remain disjoint, and the exact tuning artifact SHA-256 is still passed into confirmation.

Commit: 0908bfbd66ee3fc5fc673e3cfb75f9cfc81e5372 on PR #99. A new PR run `53109938997` was created with regression job queued; tuning/confirmation are downstream and will only be scheduled after their dependencies resolve. A push run `53109935396` was also created. No tuning or confirmatory artifact exists yet. This is workflow activation correction, not a scientific result.

### G1 fit-cost workflow

Added per-ref concurrency to `.github/workflows/nra-g1-fit-cost-profiler.yml` in commit `84597d59df8bcb69576e5e80f37bae45c20dfd1e` on PR #85. The workflow already contains paired legacy-vs-reused-global-fit profiling and tests. Existing code reuses the global fit produced by contextual discovery rather than repeating a caller-side global fit; the test asserts identical candidate/reason/global model and exactly 22 fewer support-fit attempts for a small fixed example. This is a bounded implementation optimization, not evidence of a large end-to-end speedup. The dedicated profiler workflow did not appear in the latest commit's run list, so no profiler artifact is claimed.

### Latest PR heads and relevant workflow runs

- PR #85 head `84597d59df8bcb69576e5e80f37bae45c20dfd1e`, open/draft/unmerged. Latest G1 runs include primitive tests `53109865771` (correlation sweep, global-abstention regression, primitive tests, high-dimensional null sweep queued), alternative-null PR regression `53109865774` queued (workload-profile skipped on PR by design), and push alternative-null run `53109224194` queued (regression and workload profile; matrix shards depend on regression completion). The three commits after `fa658d86601596313d1f097419f4d170ba73cb32` changed only workflow concurrency and the workload audit note; the discovery implementation remained unchanged. The push run is therefore code-relevant, but no shard artifact yet.
- PR #100 head `0bd5636907ee213e7617bff4f61d3663164140b8`, open/draft/unmerged. Current smoke run `53109445708`, PSB2 pilot `53109445774`, primitive tests `53109445716`, and general tests `53109445718` queued. PSB2 external-data job remains rights-gated; regression can run.
- PR #99 head `0908bfbd66ee3fc5fc673e3cfb75f9cfc81e5372`, open/draft/unmerged. G6 tuning run `53109938997` (PR) and `53109935396` (push) queued. New PR workflow should schedule tuning after regression; confirmatory is conditional on selector eligibility. No new output yet.
- PR #91 head `0f9ca57aa4f3f2e284285f3f6300b3fd796e0e94`, open/draft/unmerged. G7 package validation run `53109250784` queued; no artifact yet.

### Execution limits and next action

Current connector can inspect and rerun failed/cancelled jobs but exposes no workflow-dispatch or queued-job-start action. Do not claim control over GitHub runner scheduling. The workflow commits now create appropriate runs, but their jobs remain queued/pending. Avoid more commits to these branches until current jobs finish, because each commit creates/cancels additional runs and adds queue churn.

Next: poll the exact run IDs above; once completed, download raw artifacts, verify hashes/schema/seed coverage and independently recalculate critical summaries. Preserve PSB2 rights gate. If G6 selector finds no eligible configuration, report no candidate and do not run confirmation. No PR merged, no thresholds changed, no gate promoted, no external disclosure.