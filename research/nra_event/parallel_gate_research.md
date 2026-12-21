# NRA parallel gate research: evidence and experimental implications

Status: research synthesis for the seven-gate programme. This document does not change gate thresholds, claim a gate pass, or replace empirical validation.

Core question:

> Can NRA discover useful computational structures from demonstrations and outperform conventional methods on unseen tasks, when discovery and reuse costs are included?

## Evidence reviewed

### Program induction and library learning

1. Alet et al. (ICML 2021), *A large-scale benchmark for few-shot program induction and synthesis*, PMLR 139, pp. 175–186. The paper builds a naturalistic benchmark from unit tests and natural inputs and reports more than 200,000 program-induction tasks. This is a stronger external source for G2 than randomly splitting near-identical synthetic tasks.
   - https://proceedings.mlr.press/v139/alet21a.html
   - Implication: evaluate on task/program families held out as groups; preserve source benchmark train/test separation and licensing; report exact task-level success and uncertainty.

2. Shi et al. (ICLR 2024), *ExeDec: Execution Decomposition for Compositional Generalization in Neural Program Synthesis*, arXiv:2307.13883. It distinguishes forms of compositional generalization and tests decomposition on RobustFill and DeepCoder.
   - https://arxiv.org/abs/2307.13883
   - Implication: G3 should separately measure novel primitive combinations, deeper compositions, reordered compositions, and execution-subgoal generalization. Passing a bounded DSL composition suite does not establish open-ended composition.

3. Grand et al. (2023), *Lilo: Learning Interpretable Libraries by Compressing and Documenting Code*, arXiv:2310.19791. Lilo alternates program synthesis, symbolic compression/refactoring (Stitch), and documentation; it compares against library-learning baselines across string, scene, and graphics domains. The paper notes that DreamCoder's search can be computationally expensive.
   - https://arxiv.org/abs/2310.19791
   - Implication: G1/G2/G5 should measure whether learned abstractions are reusable and interpretable, and compare against both direct synthesis and library-learning baselines. Library compression alone is not evidence of useful generalization.

### Causal transfer and identifiability

4. Bing et al. (2023), *Invariance & Causal Representation Learning: Prospects and Limitations*, arXiv:2312.03580. It establishes impossibility results showing that invariance alone is insufficient to identify latent causal variables without additional assumptions.
   - https://arxiv.org/abs/2312.03580
   - Implication: G4 must state the observed variables, intervention targets, causal graph assumptions, and identifiability conditions. Prediction improvement under an intervention is not by itself causal graph discovery.

## Gate-by-gate parallel execution

| Gate | Active evidence lane | Required next evidence | Main failure mode to guard against |
|---|---|---|---|
| G1 | Contextual sparse-affine discovery and verifier; PR #9–#13 | Exclusive abstention-reason counts; full parameter/support recovery; fresh locked confirmation; broader null families; seed-clustered intervals | Validation reuse, candidate selection bias, undercounted multiplicity, reporting only accepted proposals |
| G2 | Stateful learning, program synthesis and held-out task work | Hold out task/program families; add naturalistic few-shot program tasks where feasible; compare direct baselines and learned library | Random split leakage and synthetic generator memorization |
| G3 | Bounded composition and execution decomposition | Hold out operator combinations and composition templates; sweep depth and order; compare flat search against decomposed execution | Treating a finite DSL result as unrestricted compositionality |
| G4 | PR #6 intervention-supported transfer | Vary graph structures, intervention targets, confounding strengths, and sample sizes; compare observational-only, intervention-supported, and oracle-informed baselines | Confounding prediction gains with causal identification |
| G5 | PR #8 VSA storage and PR #13 active version-space benchmark | Measure discovery/setup, serialization and runtime, query cost, peak memory, and energy where measurable; compute break-even at 1/10/100/1,000 reuses | Reporting only query count or payload bytes while omitting overhead |
| G6 | PR #11–#13 heavy-tail/correlated tests and stateful robustness | Add missingness, feature dependence, distribution shift, outliers and adversarial perturbations; report worst-case and seed-level results | One noise family or pooled task intervals hiding seed variability |
| G7 | CI workflows and artifact-backed PRs | Freeze environment, exact commands, seeds and data hashes; independent clean checkout/re-run; compare effect sizes and uncertainty | CI green being mistaken for independent reproduction |

## Common quantitative reporting rules

- Keep the already frozen gate thresholds unchanged.
- Report task count, independent seed count, train/validation/test separation, task-family separation, and all exclusions.
- Report proposal coverage and abstention rates alongside conditional accuracy.
- Include all costs: discovery, fitting, model/library storage, compilation/setup, lookup, execution and failed attempts.
- Use paired comparisons where tasks/seeds are shared. Resample at the independent seed or task-family level when those are the true independent units; do not treat every row as independent if it is clustered.
- Preserve failed controls and negative results in the report.
- A selected hyperparameter (including alpha) must be evaluated on a fresh confirmation set that was not used to select it.

## Efficiency accounting

For method m and reuse count N, report:

C_m(N) = C_discovery,m + C_setup,m + C_storage,m + N * C_inference,m

Also report measured wall time and peak memory separately; convert to energy only when measured with a documented hardware/power method. Break-even versus baseline b is the smallest N for which C_NRA(N) < C_b(N), if it exists. Do not infer an efficiency win from fewer oracle queries alone.

## Current evidence boundaries

- G3 is reported as cleared under the project's strict bounded-composition protocol; its scope remains the tested DSL and task family.
- G1 remains open. The previous heavy-tail experiment had 469/500 full mechanism recoveries (93.8% end-to-end), and its alpha sweep reused the same validation p-values; this is not confirmatory evidence.
- PR #6 showed intervention-supported prediction gains in a synthetic hidden-confounder setup; it does not identify arbitrary causal graphs.
- PR #8 showed perfect retrieval in its tested VSA configurations but a substantial serialized-payload disadvantage versus exact dictionaries for that small key-value workload.
- PR #13's active version-space artifact showed lower query count but slightly higher wall time than fixed order in one seed; no G5 pass.

This is an execution aid and literature map, not a claim that the remaining gates have been completed.
