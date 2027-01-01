# NRA parallel workstream checkpoint — 2027-01-01

## Scope

This checkpoint records parallel work on G1, G2, G4 and G5. It is an evidence/provenance update, not a gate-threshold change. All research PRs remain open and unmerged. No result below is promoted beyond its declared workload.

## G4 — shared estimator across three synthetic domains

- PR #65 remains open/draft: https://github.com/MukeshFiroda01/wisdom-ai/pull/65
- Head: `05c8bed95c3f2c6ed38fe32670bb8584a1488dc9`.
- Shared-core workflow run `52121560630`: contract tests and three-domain confirmatory rerun both succeeded.
- Artifact `17980931510`, SHA-256 `9244efad50964b507c94fdf969cd75dcb0d6fed1a1f64b140c18952472476503`.
- The same `fit_linear_with_intercept` OLS implementation is called by static intervention, temporal system-identification and dispatch adapters. Thirty-seed reruns completed for all three.
- The current evidence is a bounded pass for the declared synthetic linear-intervention domains. The report explicitly excludes real-world transfer, nonlinear learning paradigms and general causal discovery.
- Next experiment: preserve the same mechanism while replacing the synthetic domain generators with independently specified/public domain datasets and include a non-linear domain only if the unchanged mechanism can be applied without domain-specific learner forks.

## G5 — bounded prefix-cache confirmatory rerun

- PR #66 remains open/draft: https://github.com/MukeshFiroda01/wisdom-ai/pull/66
- Current head: `db220530b77305dd83bf47e5a3aff3d9b4c2a047`.
- Latest workflow run `52975414775`: regression and confirmatory jobs both succeeded.
- Latest artifact `18352023219`; ZIP SHA-256 `fb4c31ff61c872fa70f64bff2532262b029b8316c15424a062f4416d259a036d`; JSON SHA-256 `1b4e2aa3e4cfde234c2c05f62c070738bd64b809cfba8f30c7bd8437cc2eba1f`.
- Thirty seed clusters × depths 2–5 × seven timing repeats; 64-entry cache; cache construction and enumeration included in the timed call; exact candidate/counter equivalence in all 120 rows.
- Equal-weight depth-mix saving: **26.1127%**, seed-cluster 95% CI **25.3625%–26.7619%**. Frozen bounded-workload floor remains met.
- Depth 2 is weak: **4.9701%** [2.2699%, 7.1767%]; depths 3–5 show larger savings. Cache memory increases at all depths; tracemalloc is not RSS.
- The result remains limited to the version-space enumeration subroutine, not whole-pipeline NRA cost. Latest result was appended to the PR #66 result report in commit `e9be7f04449e64710490a4ee792afea417bbd209`.

## G1 — workflow execution gap and recovery

- PR #85 remains open/draft: https://github.com/MukeshFiroda01/wisdom-ai/pull/85
- Latest head after workflow trigger edits: `286d231cebff078f9adb09f64e8680602e17e020`.
- Earlier PR-head run `52754158011` executed regression tests successfully, but the 30-seed × seven-family abstention shards and aggregate were skipped because the workflow's expensive jobs are guarded by `github.event_name == 'push'`. Alternative-null and exact-mechanism workflow runs on the pull-request event likewise ran regression tests while their benchmark shards were skipped.
- Added `workflow_dispatch` triggers to the alternative-null and exact-mechanism-recovery workflow definitions on the G1 branch. These edits preserve the existing push/PR filters, 30-seed matrix, family list, validation sizes and frozen thresholds.
- No new G1 benchmark artifact is claimed from those trigger edits; the connected GitHub actions available here did not expose a workflow-dispatch operation, and the push-event run lookup returned no run for the new head. This is an execution blocker, not a scientific result.
- Next: trigger the two workflows through GitHub Actions UI or a supported dispatch action, then inspect every raw shard and aggregate. Do not infer G1 passage from regression tests.

## G2 — selector and library-capacity diagnostics

- PR #74 (library capacity): https://github.com/MukeshFiroda01/wisdom-ai/pull/74. Its 30-seed paired benchmark completed successfully in run `52151740522`; the largest tested library capacity reached 86.9935% held-out exact rate, with a paired delta of -11.3072 percentage points versus direct depth-3 synthesis. This is negative evidence for the current utility-greedy library route, not a G2 pass.
- PR #78 (pair lookahead): https://github.com/MukeshFiroda01/wisdom-ai/pull/78. Its ten-seed diagnostic completed successfully; pair lookahead achieved 75.0% held-out exact success, below direct depth-3 synthesis at 90.0% and utility-greedy at 91.67%.
- PR #82 (cost-accounting correction): https://github.com/MukeshFiroda01/wisdom-ai/pull/82. The updated implementation measures discovery and subset-search CPU time around the actual phases rather than summing inner utility timers. Regression tests and the associated benchmark workflow completed successfully; this corrects instrumentation, not the negative held-out accuracy result.
- These remain supplied nine-operator DSL diagnostics. The frozen G2 requirement of at least 95% on 200 genuinely unseen tasks has not been established. PSB2 has not yet been evaluated in this evidence set.
- Next: use an independently sourced benchmark with task-level split provenance, freeze a 200-task unseen set before selector tuning, compare direct synthesis and all reuse variants on identical tasks, and report full lifecycle costs separately from accuracy.

## Cross-lane guardrails

- Preserve the reported bounded milestone scoreboard (G3/G4/G5) and its scope notes; do not confuse bounded sub-results with broader claims.
- G1, G2, G6 and G7 are not upgraded by this checkpoint.
- No frozen thresholds changed; no PR merged; no CI success alone is treated as scientific acceptance.
- Keep negative selector and robustness results in the evidence ledger rather than replacing them with later, narrower wins.
