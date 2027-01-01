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
