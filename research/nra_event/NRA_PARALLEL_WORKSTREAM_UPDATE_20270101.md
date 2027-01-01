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
