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


### Dataset availability and licensing check (21 Dec 2026)

5. Google DeepMind's ExeDec repository provides ready-to-use JSONL test sets for both DeepCoder and RobustFill. Each domain has six files: `NONE`, `LENGTH_GENERALIZATION`, `COMPOSE_DIFFERENT_CONCEPTS`, `SWITCH_CONCEPT_ORDER`, `COMPOSE_NEW_OP`, and `ADD_OP_FUNCTIONALITY`. The README describes five compositional generalization forms plus the no-generalization control. At pinned upstream commit `ef046ce2cc3fcd024e32f5dfe00e69700dac82ed`, I fetched and parsed all 24 JSONL files:
   - `test_data`: 1,000 problems per domain/split × 2 domains × 6 splits = 12,000 problems.
   - `llm_data`: 200 problems per domain/split × 2 domains × 6 splits = 2,400 problems, each with exactly four few-shot examples (9,600 example records).
   - DeepCoder test-data records expose input strings, output strings and reference DSL programs; LLM records expose structured input/output objects and reference programs. RobustFill programs use token encodings separated by `|`, so they require a distinct parser.
   - The five OOD split names are explicitly represented in files: `LENGTH_GENERALIZATION`, `COMPOSE_DIFFERENT_CONCEPTS`, `SWITCH_CONCEPT_ORDER`, `COMPOSE_NEW_OP`, and `ADD_OP_FUNCTIONALITY`; `NONE` is the no-generalization control.
   - This is a dataset-format and count audit only; no NRA solver has yet been run on these tasks.
   - Repository: https://github.com/google-deepmind/exedec
   - Parser/format utilities: https://github.com/google-deepmind/exedec/blob/main/data/data_utils.py
   - License stated by repository: code Apache-2.0; other materials CC-BY-4.0.
   - Safety note: the upstream helper `run_python_program` uses `exec` and `eval` on generated programs. NRA integration must not execute untrusted benchmark programs in-process; use a restricted DSL interpreter or isolated sandbox and verify outputs against the published reference results.

6. The ProgRES paper repository is public and its supporting code has an MIT license, but its large dataset is hosted separately on Google Drive. The code license does not by itself establish the dataset's redistribution/use license. Do not mirror or redistribute ProgRES data until the dataset terms are verified.
   - Supporting code: https://github.com/javierlcontreras/ProgRES
   - Dataset landing page: https://alet-etal.com/progres
   - Dataset download: https://drive.google.com/drive/folders/1W22pFttN9BDkz16czSMfOoAv0V5FAkPA

**Practical ordering:** ExeDec is the lower-friction first external G2/G3 benchmark because its JSONL test sets are directly available and the repository states the data license. ProgRES is a second-stage G2 benchmark after separate dataset licensing, provenance, and download integrity checks.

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


## New empirical results added during parallel execution (21 Dec 2026)

### G2/G3 external benchmark provenance

PR #17's pinned ExeDec data-audit workflow parsed all 24 JSONL files successfully: 14,400 records total (12,000 small-model test problems and 2,400 LLM test problems with four few-shot examples each). All indices were unique/contiguous and all input/output counts aligned. SHA-256 hashes and file sizes are in artifact `17455222657`. This clears a data-ingestion/provenance prerequisite only; NRA has not yet been evaluated on ExeDec.

### G5 active version-space cost result

PR #15's 30-seed / 3,000 task-seed audit (artifact `17452659520`) compared active selection against fixed-order queries:
- Oracle-query saving: 15.955% (paired seed bootstrap 95% CI [13.535%, 18.517%]).
- Program-evaluation saving: 1.598% ([1.321%, 1.879%]).
- End-to-end wall-time saving: 0.585% ([0.164%, 0.972%]).
- End-to-end CPU-time saving: 0.464% ([-0.100%, 0.932%]).
- Held-out exact-task-rate difference: 0 pp ([0, 0]); all policies solved all 100 tasks per seed.

This does not meet the frozen G5 requirement (at least 10% end-to-end cost reduction and 95% lower bound above 5%). Fewer oracle queries did not translate into a comparable computational-cost win.

### G6 stateful structural robustness

PR #6 artifact `17454645562` covers 36 configurations and 3 seeds. Median across configuration-level exact-recovery medians was 79.50% for EDSM-Mealy, 55.25% for state merging, and 0% for prefix trees. EDSM-Mealy and state merging both fell to 0% exact recovery in the hardest tested configuration (input alphabet 4, output alphabet 4, 8 nominal states, budget 4). This is synthetic stress evidence, not a G6 pass.

### G4 intervention-supported prediction

PR #6's 10-seed experiment tested four hidden-confounder strengths and three intervention sample sizes (12 paired conditions). Relative held-out interventional RMSE reductions ranged from 37.15% to 77.82%; all paired seed-bootstrap 95% intervals excluded zero. This supports intervention value in the tested synthetic setup, not arbitrary causal discovery or graph identifiability.

## Current evidence boundaries

- G3 is reported as cleared under the project's strict bounded-composition protocol; its scope remains the tested DSL and task family.
- G1 remains open. The previous heavy-tail experiment had 469/500 full mechanism recoveries (93.8% end-to-end), and its alpha sweep reused the same validation p-values; this is not confirmatory evidence.
- PR #6 showed intervention-supported prediction gains in a synthetic hidden-confounder setup; it does not identify arbitrary causal graphs.
- PR #8 showed perfect retrieval in its tested VSA configurations but a substantial serialized-payload disadvantage versus exact dictionaries for that small key-value workload.
- PR #13's active version-space artifact showed lower query count but slightly higher wall time than fixed order in one seed; no G5 pass.

This is an execution aid and literature map, not a claim that the remaining gates have been completed.
