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
- The affine behavioural primitive module remains a bounded proof-of-functionality step. Its coefficient inference now uses a direct algebraic solution plus observation verification (linear in the number of examples), instead of enumerating the coefficient grid. This is an implementation improvement, not evidence of an NRA-wide efficiency advantage.
- A deterministic affine control benchmark now covers held-out affine inputs, quadratic and corrupted-label negative controls, and compositions of independently discovered affine components at depths 2–5. It is synthetic and scoped to the affine family; its CI execution is pending, and it does not establish open-ended discovery or cross-domain transfer.
- A bounded non-affine polynomial discovery module now uses exact rational interpolation for integer-coefficient univariate polynomials up to a declared degree, verifies all observations, rejects out-of-class fits, and supports sequential composition without claiming fusion. Its benchmark tests held-out quadratic/cubic functions, quartic and corrupted-label controls, and compositions at depths 2–3. CI execution is pending; this is still a synthetic, predefined hypothesis family, not open-ended discovery.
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


## 12. Numerical success criteria — default minimums

These are **project decision thresholds**, not universal laws or numbers mandated by NeurIPS. They are conservative starting floors informed by current empirical-research guidance: justify sample size using power/precision or pilot variability; report effect sizes and confidence intervals; disclose compute and exact reproduction settings. NeurIPS explicitly asks for suitable uncertainty reporting, reproducibility details, and compute-resource reporting. The 2026 evaluation guidelines emphasize technical soundness, significance, originality, clarity, and honest limitations. See the references at the end of this section.

Freeze these thresholds before opening the final test set. A pilot may justify stricter thresholds or a documented task-specific alternative, but thresholds must not be weakened after seeing final-test results.

### Default gate scorecard

| Gate | Minimum pass threshold | Interpretation |
|---|---|---|
| G1 — Functional discovery | At least 99% exact correctness on valid in-scope cases; 100% rejection of explicitly constructed ambiguous/inconsistent cases; false-discovery rate no more than 1% on negative controls | Applies only to the declared primitive family and input domain. Include at least 1,000 generated/property cases where feasible, plus adversarial cases. |
| G2 — Held-out generalization | At least 95% exact task success on at least 200 sealed tasks, drawn from at least 30 independently generated task instances/seeds; report task-level 95% confidence interval | The 200 tasks must not be treated as 200 independent replications if they share a generator/seed. Report both task-level and seed/family-level variation. |
| G3 — Composition | At least 90% exact success on at least 200 unseen compositions, including depth 2–5; at least 30 independent generator seeds; report each depth separately | Must beat direct synthesis or the strongest relevant composition baseline on the preregistered primary metric. Passing correctness alone does not prove efficiency. |
| G4 — Cross-domain | At least 3 structurally distinct domains; at least 2 public benchmark/workload sets per domain where suitable; at least 100 held-out cases per set; at least 90% task success or non-inferiority to the task-appropriate baseline within a predeclared 2 percentage-point margin | A domain is not passed by changing labels or input formatting. Define task-specific success and tolerances before evaluation. If 90% is inappropriate (e.g., noisy scientific prediction), preregister a justified domain metric and baseline-relative margin. |
| G5 — End-to-end efficiency | At least 10% reduction in the preregistered primary end-to-end cost metric versus the strongest fair baseline; lower bound of paired 95% CI must exceed 5%; correctness must be non-inferior within a predeclared margin (default 1 percentage point) | Include discovery, setup, conversion, execution, memory/storage and amortization. Report latency, throughput, peak memory and break-even reuse separately. A gain in one metric cannot hide a material regression in another. |
| G6 — Robustness | Retain at least 80% of the clean-condition advantage under each preregistered stress condition; no more than 5 percentage-point absolute correctness loss from clean to stress conditions; no catastrophic failure on declared adversarial/OOD controls | Report every stress condition separately. If the clean advantage is near zero, this gate cannot be passed by a ratio; require absolute baseline-relative results instead. |
| G7 — Independent reproduction | Independent clean-clone rerun reproduces the direction of the primary effect; point estimate within ±20% relative of the original effect (or within the original 95% CI when that is more appropriate); correctness within 1 percentage point | Independent reproduction must use a different person and separately provisioned environment. Publish discrepancies and failed attempts. |

### Stretch targets — aim substantially beyond the minimum floors

The gate thresholds above are the minimum pass contract. The research programme should aim for the following stronger results; these are stretch targets, not substitutes for the minimum gates and not claims that have already been achieved.

| Gate | Stretch target |
|---|---|
| G1 — Functional discovery | ≥99.9% exact correctness on at least 10,000 valid generated/adversarial cases; ≤0.1% false-discovery rate on at least 10,000 negative controls |
| G2 — Generalization | ≥99% exact task success on at least 1,000 sealed tasks spanning at least 100 independent seeds/task instances |
| G3 — Composition | ≥99% exact success on at least 1,000 unseen compositions, with depths 2–10 reported separately |
| G4 — Cross-domain | At least 5 genuinely distinct domains and 3 public workloads per domain; no domain below its preregistered success/non-inferiority threshold |
| G5 — End-to-end efficiency | ≥25% reduction in the primary total-cost metric, with paired 95% CI lower bound above 15%, while maintaining correctness |
| G6 — Robustness | Retain ≥90% of clean-condition advantage and limit correctness degradation to ≤2 percentage points under declared stress tests |
| G7 — Independent reproduction | Reproduce the direction and practical magnitude in at least 2 independent groups/environments; effect estimate within ±10% where measurement precision permits |

Do not stop at a stretch target if the system reveals a materially larger reproducible advantage. Conversely, never claim the stretch target from a small pilot. Sample size, independence, task diversity, and confidence intervals remain mandatory.

### Statistical and measurement requirements

1. **Replications:** Default to at least 30 independent seeds or independently sampled workload units for stochastic comparisons. Thirty is a floor, not a guarantee of adequate power. Use an a priori power/precision analysis based on pilot variance; increase sample size if needed to achieve 80% power for the declared minimum practically important effect, or a 95% CI half-width no larger than 2 percentage points for the primary correctness metric.
2. **Unit of analysis:** Identify the true independent unit (e.g., dataset, task family, seed, user/session, or workload instance). Do not count correlated rows, folds, or repeated measurements as independent samples.
3. **Uncertainty:** Report paired effect sizes and two-sided 95% confidence intervals for primary comparisons. Use paired bootstrap or an appropriate paired statistical method; document assumptions and multiple-comparison correction. Report exact p-values where tests are used, but do not use p < 0.05 as a substitute for a practically meaningful effect.
4. **Primary metric:** Choose one primary efficiency metric per claim before evaluation (e.g., total CPU-seconds at a specified reuse count, or end-to-end wall time). Declare correctness as a hard constraint. Treat other metrics as secondary and disclose regressions.
5. **Timing:** Use repeated process-level measurements, warmups, randomized/alternated method order, and a stable benchmark harness. Report median and p90/p95 latency where relevant, spread, machine details, and raw observations. Reject or rerun unstable measurements using a rule fixed in advance.
6. **Fairness:** Same machine, input, correctness boundary, and comparable tuning/engineering budget. Include the strongest practical conventional implementation, not just an intentionally weak baseline.
7. **Amortization:** Report total cost at reuse counts R = 1, 10, 100, and 1,000 (or justified workload-specific values). State the first R at which NRA breaks even. If it never breaks even in the tested range, say so.
8. **No universal pass by averaging:** Each domain and each preregistered primary workload must be reported separately. A strong result in one domain cannot cancel a failure in another.

### How to interpret the scorecard

- **Functional success:** G1 passes. This means the declared mechanism works in its bounded scope; it does not mean NRA is generally useful.
- **Generalization success:** G1–G3 pass. This supports a claim about the tested primitive/composition families only.
- **Practical advantage:** G1–G5 pass. This supports a scoped efficiency claim on the evaluated workloads.
- **Robust advantage:** G1–G6 pass. This supports a scoped claim across the declared stress conditions.
- **Reproduced result:** G1–G7 pass. This supports an independently reproduced, scoped research claim.
- **Broad superiority:** The scorecard alone cannot establish universal superiority over AI, ML, LLMs, or all algorithms. That would require much broader task coverage and independent evidence. Never use that phrase based only on these gates.

A failed gate is recorded as failed or inconclusive, not silently relaxed. If a threshold is unsuitable for a domain, document the reason and define an alternative before unsealing that domain's final test.

### Research basis

- NeurIPS Paper Checklist: requests reproducibility information, experimental settings, suitable statistical uncertainty/error bars, and compute-resource reporting: https://neurips.cc/public/guides/PaperChecklist
- NeurIPS 2026 Evaluations & Datasets reviewer guidelines: evaluates quality, clarity, significance, originality, and honest treatment of strengths and weaknesses: https://nips.cc/Conferences/2026/EvaluationsDatasetsReviewerGuidelines
- Sample-size and power planning guidance: recommends justifying effect sizes using relevant evidence, theory, or practical significance rather than selecting optimistic values: https://pmc.ncbi.nlm.nih.gov/articles/PMC11193916/
- Computational-method benchmarking guidance: emphasizes careful, unbiased benchmark design and well-characterized datasets: https://pmc.ncbi.nlm.nih.gov/articles/PMC6584985/
