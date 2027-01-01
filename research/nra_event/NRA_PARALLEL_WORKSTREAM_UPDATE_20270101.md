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
