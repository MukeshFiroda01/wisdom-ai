# G5 full-pipeline cost confirmation protocol

## Purpose

The bounded prefix-cache experiment establishes a speedup for version-space enumeration on its predeclared workload. It does not establish the frozen G5 whole-pipeline criterion. This protocol specifies the missing measurement; it is not a result.

## Compared systems

A. Full NRA path: task intake, primitive discovery, candidate validation, library construction/update, compilation or setup, inference/reuse, cache eviction, persistence and maintenance.

B. Conventional baseline: strongest applicable non-reuse solver using the same task inputs, output-quality target, coverage target, timeout and compute budget.

C. Ablations: NRA with prefix cache disabled; NRA with library reuse disabled; cache-only microbenchmark. Ablations explain attribution but cannot replace A vs B.

## Workload and lifecycle

Predeclare task families and task order. Evaluate reuse counts 1, 10, 100 and 1,000. Include cold start and warm steady state. Charge all discovery and library construction costs to the NRA path; charge baseline setup equivalently. Include library updates when task distribution shifts and report both stationary and shifted workloads.

## Measurements

For every run collect:
- end-to-end wall time and CPU time;
- peak process RSS and peak Python allocations separately;
- persistent storage bytes and read/write volume;
- number of discovery queries, candidate evaluations and failed/abstained proposals;
- compilation/setup, warmup, inference, update and maintenance time separately;
- exact output quality, task coverage and failure rate;
- energy only where measured with a documented device-level method.

Do not use tracemalloc as a substitute for RSS. Do not omit external calls or report them as zero; if a component cannot be measured, mark the run incomplete and provide a conservative bound.

## Statistical protocol

Use paired independent seed/task clusters and randomized execution order. Predeclare at least 30 independent clusters, at least 7 timing repeats per policy/cluster, warmups, timeout and bootstrap method. Report paired cost ratios and seed-cluster 95% confidence intervals. The primary metric is full lifecycle wall-time cost at equal quality and coverage.

## Acceptance

Keep the frozen floor unchanged: at least 10% end-to-end cost reduction and 95% CI lower bound greater than 5%. Report reuse-count break-even and whether the lifecycle ever amortizes its discovery/setup cost. No subroutine-only result can satisfy this whole-pipeline criterion.

## Required artifacts

Raw per-cluster measurements, environment manifest, exact code SHA, baseline command/config, task and split hashes, aggregation script, regression tests and a reproducibility command. Preserve negative and failed runs.
