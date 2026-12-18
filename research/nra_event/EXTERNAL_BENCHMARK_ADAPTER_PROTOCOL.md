# External Benchmark Adapter and Evaluation Protocol

**Status:** protocol design; no external benchmark results claimed.  
**Target branch:** `research/nra-library-generalization-controls`  
**Purpose:** move NRA evaluation beyond repository-authored synthetic generators without conflating different research capabilities or silently changing the seven acceptance gates.

## Decision

Use three independent benchmark families, but evaluate each with a task-appropriate adapter and baseline:

1. **Program synthesis:** PSB2 first, then a carefully selected SyGuS-Comp subset.
2. **Relational systematic generalization:** CLUTRR.
3. **Temporal prediction/classification:** selected UCR/UEA datasets.

These are not one interchangeable leaderboard. They test different capabilities. Report per-domain results and only aggregate when a common, predeclared metric is meaningful.

## 1. Source and licensing checks

| Suite | Source | Scope | Data / code terms and handling |
|---|---|---|---|
| PSB2 | https://zenodo.org/records/5084812 | 25 general program-synthesis problems | Zenodo record lists a 2.1 GB archive but its displayed rights/license field is blank. Do not assume the dataset is public-domain or redistribute it until the dataset rights are clarified. The maintained Python loader can fetch individual problem data on demand. Its repository states EPL-2.0 for the loader code; that does not automatically establish the dataset license. |
| SyGuS | https://sygus-org.github.io/artifacts/ | Syntax-guided synthesis with semantic constraints and grammars | Public competition artifacts and solvers are available through the SyGuS community/StarExec. Record the exact competition year, benchmark file, solver version, and each artifact's license before bundling or redistribution. |
| CLUTRR | https://github.com/facebookresearch/clutrr | Relational reasoning from text; held-out combinations of logical rules and noise facts | Repository states CC-BY-NC 4.0. Suitable only for research use consistent with non-commercial terms; do not use as a commercial training/evaluation asset without permission. Preserve attribution and citation. |
| UCR/UEA | https://timeseriesclassification.com/ | Univariate/multivariate time-series classification and regression | Archive supplies datasets, reference results, and links to code. Verify dataset-specific terms and attribution before redistribution. Prefer scripted download from the source and store dataset checksums. |

No benchmark is included in a distributable release until data and software rights have been checked separately.

## 2. Capability boundaries

- PSB2/SyGuS evaluate program induction/synthesis under a specified input-output or logical specification. They do not directly establish natural-language reasoning or general intelligence.
- CLUTRR evaluates extraction and composition of relations, including generalization to held-out rule combinations. It does not establish open-world knowledge or unrestricted language understanding.
- UCR/UEA evaluates temporal prediction/classification. It does not, by itself, test primitive discovery or symbolic reasoning.

A result in one family must not be described as evidence of transfer to another family.

## 3. Frozen evaluation protocol

Before running any test task:

1. Pin repository commit, Python/runtime versions, dependency lock, adapter version, baseline versions, benchmark release, and dataset checksums.
2. Publish a manifest of task IDs, source/version, license notes, train/validation/test split rules, random seeds, metric definitions, timeout, memory cap, and exclusions.
3. Separate development tasks from the locked test set. Do not tune grammar, thresholds, prompts, or hyperparameters on test outcomes.
4. Preserve every task outcome, including timeouts, invalid outputs, abstentions, crashes, and resource-limit failures. Do not report accepted-only accuracy as overall accuracy.
5. Run at least 10 independent seeds where stochasticity applies; report per-seed results and paired confidence intervals where comparisons are paired.
6. Run negative controls and ablations. A method that only works with hand-authored task-specific rules is not evidence of general discovery.
7. Archive raw per-task outputs and machine-readable environment metadata.

## 4. Domain-specific protocol

### A. PSB2 program synthesis

**Initial scope:** begin with a small, predeclared, structurally varied subset rather than downloading the full 2.1 GB archive. Use the maintained Python loader to obtain individual problem datasets where possible.

For each selected problem:
- Respect supplied edge cases and use a deterministic, documented split of randomly generated examples.
- Train/synthesize from the training examples only; choose candidate programs using a separate validation split.
- Evaluate exact output match on locked examples and additional generated counterexamples.
- Record program validity, exact accuracy, synthesis wall time, CPU time, peak RSS, search/evaluation count, and persistent representation size.
- Apply per-task timeout and memory caps equally to NRA and baselines.

**Baselines:** supplied PushGP reference implementation where applicable; direct hand-coded/reference solution as an upper-bound correctness check (not a fair synthesis baseline); a simple enumerative or grammar-guided baseline where a compatible implementation exists. Compare under matched primitives, examples, time, and memory budgets. Do not compare an NRA system given extra task-specific information against a baseline that is not.


### PSB2 first-wave task shortlist (predeclared before running NRA)

Use these eight tasks for the first adapter smoke/evaluation wave. The selection is intended to span different input/output structures, not to maximize NRA's expected score:

| Task | Main structure exercised | Why included |
|---|---|---|
| `gcd` | Numeric algorithm / iterative state | A compact algorithmic task with a strong conventional baseline. |
| `fizz-buzz` | Branching and modular predicates | Checks conditional composition and output formatting. |
| `camel-case` | String tokenization and transformation | Tests sequence/string operations and boundary handling. |
| `indices-of-substring` | String search with overlapping matches | Exposes off-by-one and overlap errors. |
| `leaders` | Vector scan / suffix condition | Requires reasoning about later elements, not just local mapping. |
| `find-pair` | Vector search with target constraint | Tests relational selection and duplicate/negative cases. |
| `mastermind` | Multiset matching plus positional matching | Tests two interacting counting rules. |
| `bowling` | Stateful parsing and scoring | Tests sequential state and special-case transitions. |

The PSB2 paper defines the task semantics and input/output types; consult the reference implementation for exact edge-case behavior. The suite's original PushGP study used 100 runs per task and 2,000 unseen test cases, and reported that PushGP solved 17 of 25 tasks in at least one run; use these results as historical context, not as a directly comparable result unless the same protocol and resources are reproduced. Cite Helmuth and Kelly (GECCO 2021, DOI 10.1145/3449639.3459285).

For the first implementation smoke test, use one small problem (for example `gcd`) and a tiny local fixture. Do not download or evaluate the full task pool until the adapter's split integrity, reference semantics, license status, and baseline harness are checked. The eight-task list is a first wave, not a substitute for reporting full-suite coverage later.



### PSB2 scoring protocol: official criteria and published reference results

The PSB2 paper recommends 200 training examples and 2,000 unseen test examples per problem, and a fixed program-execution budget of 60 million program executions per synthesis run. A run is a success only when the synthesized program passes **every training case and every test case**. The paper recommends success rate over 100 independent synthesis runs as the primary metric; training fitness alone is not a successful solution. The reference PushGP setup used a population of 1,000 and 300 generations, allocating the 60 million execution budget across training cases and individuals. Different systems may allocate the same budget differently, but must report the actual budget and ensure a fair comparison.

Published PushGP results for the eight predeclared tasks (successes out of 100 runs):

| Task | PushGP successful runs | Generalization rate among training-perfect programs |
|---|---:|---:|
| GCD | 8 | 0.67 |
| Fizz Buzz | 25 | 0.96 |
| Camel Case | 1 | 1.00 |
| Find Pair | 4 | 1.00 |
| Indices of Substring | 0 | — |
| Leaders | 0 | — |
| Mastermind | 0 | — |
| Bowling | 0 | — |

These are useful historical reference points from the published paper, not results from a current rerun on the same hardware or necessarily identical dataset sampling. They should not be treated as a matched baseline until Clojush/PushGP is run under a pinned environment and identical task splits/budget. Clojush's PSB2 implementation is available at the `psb2-v1.0` release; the source project declares EPL-1.0. Dataset terms remain a separate licensing question.

The current evaluator now uses exact output equality for integer, string, vector, and float outputs. No arbitrary floating-point tolerance is silently applied. If a task's official reference semantics require a tolerance, it must be justified from the official implementation and frozen in the task manifest before evaluating candidates.

### Compatibility audit: current NRA prototype versus PSB2

This is an explicit blocker discovered during adapter integration. The current `program_induction.py` synthesizer accepts only `Sequence[int] -> Sequence[int]` examples and enumerates compositions of nine list operators: reverse, sort, rotate-left, add-one, add-two, negate, keep-even, keep-odd, and unique. It does not implement scalar inputs, strings, floats, booleans, multiple inputs, multiple outputs, or general control flow. The current affine primitive learner is also limited to exact elementwise affine sequence maps. Therefore **the existing learner cannot directly solve any of the eight predeclared PSB2 tasks as specified**; some tasks have compatible-looking substructures, but no task should be counted as solved until the exact input/output contract and full test split are supported.

| Predeclared task | Official PSB2 input → output type | Missing capability in current prototype |
|---|---|---|
| GCD | two integers → integer | scalar arguments, integer control/Euclidean iteration |
| Fizz Buzz | integer → string | scalar input, divisibility branches, string outputs |
| Camel Case | string → string | string tokenization, case transformation, string assembly |
| Indices of Substring | two strings → integer vector | multiple inputs, string search, overlapping-match semantics |
| Leaders | integer vector → integer vector | right-to-left scan and comparison against suffix maximum |
| Find Pair | integer vector + target integer → two integers | heterogeneous arguments, pair search, multiple scalar outputs |
| Mastermind | two four-character strings → two integers | character/multiset counting and multiple outputs |
| Bowling | roll-card string → integer | string parsing and stateful frame-scoring control flow |

Source: Helmuth and Kelly, *PSB2: The Second Program Synthesis Benchmark Suite*, GECCO 2021, Table 1 and task descriptions, DOI 10.1145/3449639.3459285. The paper explicitly identifies integers, floats, Booleans, characters, strings, integer vectors, and float vectors across the suite, and notes multiple-output problems.

**Implementation decision:** do not extend the nine-operator DSL with eight task-specific hard-coded solvers and then call that generalization. The next research implementation must define a typed, compositional instruction language and a common interpreter, with explicit signatures and resource accounting. Keep the task-specific reference implementations only as evaluation oracles. Compare against at least (a) direct task-specific reference algorithms as an upper bound, (b) a conventional typed enumerative/grammar-guided synthesis baseline over the same grammar and budget, and (c) the published PushGP results as historical context—not as a directly comparable rerun. Report unsupported tasks and timeouts as failures/coverage, not exclusions.

A minimal first vertical slice should use the `gcd` task because its contract is small and its conventional algorithm is clear. It must still be learned from examples through the frozen typed grammar, not injected as a special-case GCD implementation. Only after that vertical slice works should the harness expand to the remaining seven tasks.

### B. SyGuS

Select benchmark instances before tuning, spanning at least two theory/grammar categories (for example, linear integer arithmetic and bit-vectors, if supported by the candidate system).

For every instance:
- Use the official syntax and semantic constraints without modifying them.
- Validate synthesized candidates with the official verifier or an independent SMT-based check.
- Report solved/unsolved, validity, runtime, memory, and timeout.
- Compare with at least one public competition solver on the same instance and resource limits.
- Separate solved-instance rate from runtime conditional on solving.

A candidate that passes sampled input-output tests but fails the formal constraint is incorrect.

### C. CLUTRR

Use the official generator and documented splits. Freeze held-out rule-combination levels and noise settings before evaluation.

Compare:
- NRA relational/primitive composition.
- A symbolic relational closure / rule-composition baseline.
- A simple statistical or neural baseline if a reproducible implementation and matched data budget are available.

Report exact relation accuracy, performance by reasoning depth, held-out-combination accuracy, noise robustness, abstention, and calibration where applicable. Ensure entity names, story templates, and generated examples do not leak across splits in ways that reveal the answer.

**License:** CC-BY-NC 4.0. Keep use non-commercial unless separate permission is obtained.

### D. UCR/UEA temporal tasks

Choose a small predeclared set spanning univariate and multivariate series, different sample sizes, and different sequence lengths. Use the archive's recommended train/test splits; never randomly mix observations across a time series if that creates temporal leakage.

Compare against appropriate established methods available in aeon (for example, nearest-neighbor distance-based and tree/interval-based methods where suitable), plus a simple statistical baseline. Tune only on training/validation data.

Report accuracy or task-appropriate error, runtime, peak RSS, model/representation storage, training/update cost, and performance under documented missingness/noise/shift perturbations. Keep classification, regression, and forecasting metrics separate.

## 5. Fair cost accounting for G5

For every domain, measure the complete pipeline:

- data parsing and preprocessing;
- discovery/training and hyperparameter selection;
- compilation/conversion/warm-up;
- inference or task solving;
- updates/retraining under new data;
- persistent storage and temporary peak memory;
- maintenance cost where it can be operationalized;
- energy only when a reliable measurement facility is available.

Report wall-clock median and p95, CPU time, peak process RSS, Python allocations as a separate metric, and persistent bytes. Include reuse counts 1, 10, 100, and 1,000 with actual repeated-batch measurements where feasible; do not label arithmetic extrapolations as measured break-even.

A G5 pass still requires the existing criterion: at least 10% end-to-end cost reduction, with the lower bound of the 95% confidence interval above 5%, at matched task quality and coverage.

## 6. Gate mapping (unchanged)

- **G1 discovery:** only tasks that require inferring reusable primitives; count false discoveries, wrong accepted programs, and abstentions.
- **G2 generalization:** locked unseen tasks and/or unseen task generators, not merely new examples from a familiar generator.
- **G3 composition:** held-out compositions and depths 2–5, with direct-solving and synthesis baselines.
- **G4 transfer:** at least three genuinely independent domains; the proposed suites are candidates, not a pass until one frozen protocol/representation transfers without post-test hand-engineering.
- **G5 efficiency:** full cost accounting above.
- **G6 robustness:** predeclared noise, missingness, distribution-shift, adversarial, and mechanism-change stress tests; retain at least 80% of clean-condition advantage.
- **G7 reproduction:** independent group(s) reproduce frozen results within ±20%; internal seeds and GitHub Actions do not qualify.

The seven numerical thresholds in `NRA_SEVEN_GATE_EVIDENCE_LEDGER.md` remain unchanged.

## 7. Immediate implementation order

1. Implement a small PSB2 adapter with lazy per-problem loading and dataset checksum capture. First verify data rights before committing downloaded data.
2. Implement a SyGuS parser/runner adapter only after selecting compatible benchmark instances and a verifier.
3. Implement CLUTRR generation/split adapter, with license notice and leakage tests.
4. Implement UCR/UEA adapter and aeon baseline harness.
5. Run smoke tests on tiny samples, inspect raw outputs, then freeze the first external evaluation manifest.
6. Publish results only after all methods run under matched budgets.

## Current decision

This document defines a path to external validation; it is not itself evidence that NRA works on these suites. No external benchmark has been run by this protocol yet. Overall gate status remains unchanged until measured results satisfy each complete criterion.
