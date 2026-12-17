# NRA Evidence and Validation Protocol

**Status:** Binding research protocol.  
**Purpose:** Prevent untestable claims, benchmark leakage, synthetic-only progress, and work that does not reduce uncertainty.

## 1. Falsifiable research question

Can a system discover reusable computational primitives from observations, compose them into algorithms for unseen tasks, and reduce end-to-end computational cost versus strong task-appropriate baselines without sacrificing correctness or generalization?

This is a hypothesis, not an established result. "NRA is better" is not an acceptable claim until the evidence gates below are passed.

Every result must identify the workload, input distribution, hardware/software environment, baselines, metrics, uncertainty, and limitations. No universal superiority claim may be inferred from one task family or one machine.

## 2. Claim ladder — no skipping levels

| Level | Permitted claim | Minimum evidence |
|---|---|---|
| 0 — Concept | Proposed mechanism or architecture | Specification and explicit assumptions |
| 1 — Functional | Implementation performs its stated operation | Unit, property, negative, and adversarial tests |
| 2 — Generalizing | Discovered primitives work on unseen inputs/tasks | Locked holdouts, independent task families, leakage audit |
| 3 — Efficient | Reduces a named cost against strong baselines | Matched end-to-end benchmarks, uncertainty intervals, complete cost accounting |
| 4 — Robust | Gains survive scale, noise, shifts, and ablations | Stress tests, scaling curves, ablations, independent seeds |
| 5 — Independently reproduced | Another person/environment reproduces the result | Clean-clone instructions, pinned artifacts, independent rerun |

Passing a unit test does not establish generalization. A shorter representation does not establish faster execution. A CI pass establishes only that the checked tests passed in that CI environment.

## 3. Non-negotiable rules

1. **No invented execution:** Never say code ran, tests passed, a benchmark completed, or a repository changed unless a tool result confirms it.
2. **Separate evidence classes:** Label results as local, CI, user-machine, or independent reproduction.
3. **No background-work claims:** Work advances only when tools are actually invoked in the current session.
4. **No synthetic-only conclusion:** Synthetic DSLs debug mechanisms. A domain-level claim requires at least one public, independently sourced benchmark per claimed domain.
5. **No moving test set:** Keep training, validation, and final test sets separate. Do not tune after viewing final-test outcomes. If the test informs a change, it becomes development data and a new untouched test is required.
6. **No cherry-picking:** Report every preregistered task, seed, metric, baseline, failure, and exclusion. Exclusions require reasons recorded before examining outcomes.
7. **Strong, fair baselines:** Compare simple direct code, optimized conventional algorithms, standard-library implementations, and the strongest relevant established method. Match inputs, hardware, correctness requirements, tuning budget, and measurement boundary.
8. **End-to-end accounting:** Include discovery/training, compilation, conversion, setup, execution, memory, persistence, and maintenance. Report execution-only results separately.
9. **Correctness before speed:** Faster incorrect output is a failure. Exact tasks require exact equality; approximate tasks require declared tolerances and error distributions.
10. **Complexity is not timing:** Report theoretical time/space complexity where meaningful, and measured performance separately.
11. **No universal extrapolation:** State where the approach loses, ties, or is inapplicable. Report regressions.
12. **Stop rules:** If a mechanism fails a preregistered gate, document the negative result and change the hypothesis or mechanism. Do not keep adding layers to rescue a failed claim.

## 4. Required capabilities

### A. Primitive discovery
- Infer executable operations from input/output observations, not merely select or rename a fixed operator vocabulary.
- State the hypothesis/search space and its limits.
- Reject underdetermined, inconsistent, noisy, and out-of-distribution examples appropriately.
- Measure false discovery rate and discovery cost.
- Test predictions on unseen inputs.

### B. Algorithm composition
- Compose independently discovered primitives into multi-step procedures.
- Solve held-out compositions not explicitly demonstrated during discovery.
- Measure composition depth, search effort, failure rate, and combinatorial growth.
- Compare with direct synthesis, hand-written algorithms, program synthesis, and relevant learned/symbolic methods.

### C. Cross-domain generalization
Evaluate structurally distinct families, not cosmetic variants of one DSL:
- numeric functions and sequence transformations;
- list and data transformations;
- graph or state-transition problems;
- one real-world workload selected before tuning.

Use public datasets or benchmark definitions with provenance and fixed splits. A domain counts only if the discovery procedure is genuinely exercised there.

### D. Adaptive computation
- Show that the system selects different procedures when workload characteristics change.
- Compare with the fixed best algorithm and a simple hand-designed selector.
- Include selector overhead and wrong-selection penalties.

### E. Resource efficiency
Measure, where applicable:
- wall-clock discovery time and execution latency (median, p90/p95);
- throughput;
- peak resident memory and allocation volume;
- persistent model/library size;
- CPU time and utilization;
- energy only with a documented instrument or validated method;
- correctness and quality;
- amortization and break-even number of uses.

For a primitive reused R times, report:
total_cost(R) = discovery_cost + conversion_cost + R * execution_cost + storage_and_maintenance_cost.

Show break-even R against each baseline. Never hide discovery cost behind execution-only speedups.

## 5. Benchmark design

### Workload selection
- Choose tasks because they represent meaningful workloads, not because NRA already performs well on them.
- Record dataset/source/version/license, preprocessing, split construction, and checksums.
- Include small, medium, and large scales; publish scaling curves.
- Include easy, typical, hard, adversarial, noisy, and out-of-distribution cases where relevant.

### Baselines
For each task include:
1. direct transparent reference implementation;
2. optimized conventional algorithm or standard library;
3. strongest practical domain-specific baseline;
4. relevant research baseline when feasible;
5. NRA ablations: no discovery, no composition, no adaptation, no memory/reuse.

Do not compare NRA to an intentionally weak strawman. If a baseline cannot be run, disclose why and do not imply it was beaten.

### Experimental protocol
- Freeze hypothesis, datasets, metrics, baselines, tuning budget, seeds, and exclusion rules before final evaluation.
- Tune on training/validation only. Keep a sealed final test.
- Use paired workloads and seeds where possible.
- Randomize or alternate run order to reduce time/order bias.
- Warm up consistently; run repeated independent processes; record raw observations and environment metadata.
- Use a reliable timing harness such as pyperf where appropriate; inspect distributions and instability rather than reporting a single stopwatch result.
- Report median and spread, paired effect sizes, and confidence intervals. Use bootstrap intervals or an appropriate paired test; correct for multiple comparisons when many outcomes are tested.
- Do not treat many correlated inputs from one seed as independent replications.
- Preserve raw results and exact commands.

## 6. Required experiment record

Every experiment must have a machine-readable result and a report containing:
- experiment ID, date, commit SHA, hypothesis and status (planned/running/passed/failed/inconclusive);
- implementation and configuration;
- dataset provenance, version, checksums, split and seed;
- hardware, OS, runtime, dependencies and versions;
- baseline names, versions, configurations and tuning budgets;
- exact commands and environment variables;
- correctness results and failure cases;
- discovery/setup/execution costs separately;
- memory, latency, throughput and other relevant metrics;
- raw data location and analysis script;
- statistical method, effect size and uncertainty interval;
- deviations, exclusions, limitations and next decision.

No result without this record may support a performance claim.

## 7. Independent verification

Before a Level 5 claim:
- A person other than the implementer follows reproduction instructions from a clean clone.
- Dependencies and runtime versions are pinned.
- Data and artifacts are downloadable with checksums.
- The run does not depend on private local files, undocumented state, or developer credentials.
- Differences between original and reproduced environments are recorded.
- Failed reproduction attempts are published too.

Project CI is automated checking, not independent verification.

## 8. Decision gates and stop conditions

| Gate | Pass condition | If it fails |
|---|---|---|
| G1 Functional discovery | Correctly infers bounded primitives; rejects ambiguity and noise cases | Fix discovery/identifiability before adding domains |
| G2 Held-out generalization | Beats trivial memorization/control on sealed inputs and tasks | Narrow or reject generalization claim |
| G3 Composition | Composes discovered primitives for unseen compositions with high correctness | Investigate representation/search failure |
| G4 Cross-domain | Works on at least three structurally distinct domains including a public real workload | Keep claim limited to demonstrated domain |
| G5 End-to-end efficiency | Beats strongest fair baseline on a preregistered metric after all costs, with uncertainty | Report no efficiency advantage |
| G6 Robustness | Advantage persists across scales/seeds/noise and appropriate ablations | Report fragility and boundary |
| G7 Independent reproduction | Independent clean rerun confirms key result | Claim remains unverified |

A gate may pass in one domain and fail in another. Results are scoped, not averaged into a vague "overall win".

## 9. Current project status — baseline truth

- Existing token-library and joint-candidate experiments are narrow synthetic program-learning studies.
- The joint-library result improved over its depth-2 direct baseline but did not beat its depth-3 direct baseline; it did not establish execution-speed or memory gains.
- The affine behavioural primitive module is a bounded proof-of-functionality step. It does not establish open-ended discovery, cross-domain transfer, or efficiency.
- CI runs must be reported by actual final status. Queued is not passed.
- Cross-domain validation and independent reproduction are not established.

These are constraints on claims, not reasons to abandon the research question.

## 10. Immediate research sequence

1. Stabilize and test behavioural primitive discovery; add property-based and adversarial tests.
2. Add noise/ambiguity handling and sealed held-out evaluation.
3. Implement composition over discovered primitives and test unseen compositions.
4. Build a benchmark harness reporting discovery + setup + execution + memory + break-even reuse.
5. Add public workloads and strong baselines one domain at a time.
6. Run ablations and scaling studies.
7. Freeze a candidate result and request independent reproduction.

Do not add more architecture components until the current stage passes its gate or produces a documented, interpretable failure.

## 11. What would prove a better approach?

A defensible claim must be narrow and quantitative:

> On workload family X, using fixed dataset split Y and hardware Z, NRA version/commit A achieved correctness Q and reduced end-to-end cost by D versus baseline B (paired confidence interval CI), including discovery and setup costs. It generalized to sealed tasks T, and independent reproduction obtained result R. It did not improve on workloads W.

That is stronger science than claiming NRA is generally more intelligent or efficient. Broad superiority requires broad, independent evidence.
