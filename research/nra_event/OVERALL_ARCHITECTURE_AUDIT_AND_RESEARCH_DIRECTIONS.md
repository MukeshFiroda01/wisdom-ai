# NRA Overall Architecture Audit and Research Directions

**Audit revision:** `3e7b6bd018f0b574ab96dc143234cb20af6cfee8`  
**Audit date:** 2026-12-18  
**Scope:** repository architecture, research prototypes, benchmark reports, integration boundary, and candidate research directions.  
**Status:** engineering/research audit; not a claim that NRA is a validated general intelligence architecture.

## 1. Executive finding

NRA currently contains a broad portfolio of useful experiments, but it is not yet one integrated learning-and-reasoning system. The repository has at least three distinct tracks:

1. `research/nra_event/`: isolated algorithms for sparse/event updates, KB queries, program induction, symbolic mechanisms, state machines, and predictive updates.
2. `backend/cognition/nra_x/`: a streaming numerical predictor with spectral features, online updates, episodic memory, regime models, planning, confidence, and adaptive execution.
3. `backend/cognition/nra_adapter.py`: an explicitly opt-in, shadow-only operational telemetry adapter. It does not alter WISDOM answers, planners, tools, or cognition.

These tracks do not yet demonstrate a shared end-to-end loop that learns reusable concepts from open-ended experience, composes them into procedures, tests causal predictions, remembers exact evidence, and selects computation under a resource budget. This integration gap is the highest-level blocker.

The strongest direction is therefore not to add more isolated demos. It is to define a small common computational substrate, connect only mechanisms that survive independent tests, and evaluate the resulting system on public task families against strong conventional baselines.

## 2. Confirmed code and evidence findings

### 2.1 Primitive induction and reusable program libraries

The current candidate inducer in `program_candidate_induction.py` enumerates every operator sequence up to a fixed depth using a Cartesian product. Its search grows exponentially with depth and operator count. It evaluates complete candidate programs against all demonstrations; there is no type-directed grammar pruning, partial-execution pruning, equivalence-class compression, or counterexample-guided refinement in this enumerator.

The 30-seed shared-mechanism report records:
- direct synthesis: 158/180 held-out tasks solved;
- library-assisted synthesis: 34/180;
- library wins: 0/30 seeds;
- median learned primitive count: zero.

This is a failure of the current library-learning pipeline, not proof that reusable programs cannot work. The report identifies loss of alternative exact-fit programs as a likely cause. Retaining candidate sets is a reasonable correction, but candidate enumeration and joint selection costs must be charged and compared at equal search depth and information budget.

**Decision:** do not claim program-library generalization or a search-speed advantage yet.

### 2.2 Contextual mechanism discovery

The December 18 audit found that the contextual candidate can mistake variance-only changes for conditional-mean changes. In the validation-size stress test, the false-acceptance fraction among proposed variance-only candidates rose from 10/23 at 250 validation examples to 17/23 at 4,000. More validation data did not repair the current decision rule.

The repository now contains:
- a held-out residual-mean verifier using a Welch-style normal-reference approximation;
- a variance-aware validation benchmark fitting context-dependent variance models to both global and contextual mean candidates.

Important remaining risks:
- the verifier's normal-reference p-value is approximate;
- candidate context/threshold selection creates a multiple-testing problem unless the candidate search and family-wise/type-I error budget are handled explicitly;
- Gaussian log-score can be misspecified under heavy-tailed noise;
- a single validation split does not establish calibration across task families.

The current December 18 workflow was still running at the time of this audit; no result from its unfinished variance-aware steps is treated as passed.

**Decision:** contextual mean discovery remains unvalidated until it passes predeclared variance-only, heavy-tail, correlated-feature, multiple-candidate, and independent-seed controls with useful coverage.

### 2.3 Event-driven activation and backend selection

The incremental activation code maintains source-to-target contributions and updates only affected targets. This is a valid incremental algorithm for the defined graph operation, but its Python data structures are not a low-level computational substrate.

The recorded 4,096-node benchmark reports SciPy CSR as fastest in every measured case, including 1% changed-source cases. The event method can beat dense NumPy/BLAS in some low-change conditions, but loses to CSR. Its Python object payload estimate also omits substantial object and allocator overhead.

The profile-calibrated planner was rejected: it selected SciPy CSR for all 16 held-out cases and had exactly the same regret as fixed SciPy CSR. It did not learn a useful routing policy.

**Decision:** retain event updates only where they demonstrate a real advantage over optimized CSR/native implementations, including build, update, RSS, and amortization. Replace the learned planner with a simple measured policy unless a learned policy beats the best fixed policy on shifted workloads.

### 2.4 Knowledge-base query and graph inference

The KB already has subject, predicate, and object indexes. A duplicate composite index did not establish a safe overall inference advantage. The selective query planner helped one skewed predicate-plus-object query by about 47.9x, while most other query shapes were slightly slower. The adjacency cache is a read-amortization experiment, not a new inference algorithm, and its own report documents LRU-order and update-invalidation constraints.

**Decision:** avoid adding redundant indexes. Evaluate compiled packed adjacency only against representative WISDOM graphs, exact path/confidence/order semantics, mutation workloads, process RSS, and cold-build amortization.

### 2.5 Stateful learning

The stateful experiments show that EDSM/state-merging can infer compact deterministic finite-state machines from episodes. They also show serious sensitivity to alphabet size, episode truncation, and sample budget. EDSM is an established automata-learning baseline, not a novel NRA algorithm.

**Decision:** use automata learning as a baseline and as a possible procedural-memory component. New work must test noisy, stochastic, partially observed, and genuinely unseen transition families before claiming broad state learning.

### 2.6 NRA-X streaming predictor and WISDOM integration

The NRA-X code is a small numerical time-series system. Its spectral band-energy representation is domain-specific; the world model clusters a compact feature signature into a bounded number of regimes; the episodic memory uses a bounded linear nearest-neighbor scan; planning is one-step over a known action set; and the adaptive predictor uses block-level error comparisons against persistence.

These are useful, inspectable mechanisms for streaming numerical signals. They do not establish language understanding, open-ended concept formation, causal reasoning, or general planning. The adapter is explicitly shadow-only and disabled by default, so it is not evidence that NRA currently powers WISDOM's cognition.

**Decision:** keep the telemetry track separate from general NRA architecture claims. Reuse components only after a shared interface and task-level evidence exist.

## 3. Cross-cutting architectural problems

1. **Fragmentation:** experimental mechanisms have different state formats, interfaces, and assumptions. There is no common task/observation contract or unified state lifecycle.
2. **Weak open-ended discovery evidence:** several experiments use supplied operator sets, bounded hypothesis families, or synthetic generators. They test implementations, not unrestricted invention of useful primitives.
3. **Search complexity:** program enumeration and candidate-set selection can grow combinatorially. No demonstrated general solution yet bounds search while preserving coverage.
4. **Representation mismatch:** numeric spectral features, symbolic graphs, finite-state machines, program tokens, and vector representations are not yet connected by tested conversion/grounding contracts.
5. **Memory semantics:** episodic, semantic, procedural, working, and cache memory are described architecturally, but a unified implementation with provenance, versioning, forgetting, contradiction handling, and bounded retrieval is absent.
6. **Uncertainty and abstention:** uncertainty signals exist in separate prototypes, but there is no common calibrated decision layer that distinguishes novelty, noise, ambiguity, model misspecification, and missing evidence.
7. **Causal identification:** predictive changes are sometimes interpreted as mechanism changes. Observational fit alone cannot identify causal structure; interventions or explicit identifiability assumptions are required.
8. **Cost accounting:** many microbenchmarks omit one or more of process RSS, conversion/build, compilation, persistent storage, update, concurrency, energy, or reuse break-even.
9. **Benchmark concentration:** synthetic task families dominate. Public, independently sourced task families and a locked final test suite are still needed.
10. **No end-to-end comparison:** there is no demonstrated comparison of the complete NRA system with a small Transformer, GRU/LSTM, SSM, neuro-symbolic/program-synthesis baseline, and strong task-specific algorithms at matched quality and resource limits.

## 4. Candidate research directions to investigate

These are candidate families, not claims of novelty or guaranteed wins.

| Direction | What to test | Likely leverage | Main risk / baseline |
|---|---|---|---|
| Typed program induction + counterexample-guided search | infer typed operators, retain version spaces, use counterexamples to prune | reusable exact procedures | combinatorial search; compare enumerative synthesis, SyGuS/SMT, domain algorithms |
| Minimum-description-length shared mechanisms | jointly select programs and abstractions by total corpus code length | discover reuse across tasks | compression can overfit; compare no-library and direct synthesis at equal budget |
| Active experiment design | choose the next input/intervention that best separates competing hypotheses | reduce examples and search | oracle leakage and expensive query selection |
| Predictive residual event graphs | update only dependencies affected by verified prediction errors | sparse adaptation | error propagation and dense-change regimes; compare incremental dataflow and CSR |
| Causal mechanism learning | separate correlation, regime shift, and intervention response | robust transfer | causal non-identifiability; compare causal discovery and invariant prediction |
| Fast weights / associative memory | write temporary bindings and retrieve exact recent structure | fast adaptation | interference/capacity; compare modern Hopfield, kNN, and retrieval baselines |
| HDC/VSA | binary/bipolar binding, bundling, and cleanup memory for symbolic associations | low-precision compositional operations | dimension and retrieval cost; compare exact symbolic and learned embeddings |
| SSM / recurrent state / fast state | compress temporal history into bounded state | streaming and long context | exact recall and induction failures; compare GRU, SSM, and Transformer |
| Sparse/event-driven compiled kernels | native/Numba/C++ kernels with CSR-compatible layouts | local update efficiency | hardware and activity dependence; compare SciPy/Numba/C++ CSR |
| Predictive coding and adaptive computation | allocate compute to uncertainty/residuals with calibrated stop rules | avoid unnecessary inference | miscalibration; compare fixed-budget and early-exit baselines |
| World-model planning | learn transition models and plan over action consequences | stateful action and counterfactuals | model bias and horizon error; compare model-free and model-based RL |
| Distillation/quantization/conditional computation | compress a small neural prior and activate only relevant modules | language/generalization at lower cost | accuracy loss and training cost; compare quantized small models and MoE routing |
| Information-theoretic memory | retain sufficient task-relevant state with explicit rate-distortion bounds | compact memory | future task unknown; compare full replay and standard compression |
| Cellular/self-organizing computation | local rules for distributed memory and adaptive structure | local parallel updates | difficult control and proof; compare cellular automata/reservoir systems |

The literature supports several of these as real alternatives or complements—notably state-space/recurrent models, HDC/VSA, memory-augmented systems, and hybrid architectures. Their strengths are workload-specific; none should be assumed to replace all transformer capabilities.

## 5. A new candidate mechanism: counterexample-guided predictive program graph

Proposed name for investigation: **CPPG (Counterexample-guided Predictive Program Graph)**. This is a research hypothesis and working design label, not a novelty claim.

### State

Maintain a typed directed graph whose nodes represent:
- observed variables/entities and exact evidence;
- candidate latent state variables;
- executable primitive hypotheses;
- predicted values/relations;
- uncertainty and provenance.

Edges represent typed dependencies, temporal transitions, or composition. Store exact observations separately from inferred abstractions.

### Learning loop

1. **Observe:** store an exact event with source, time, and context.
2. **Predict:** use current graph/programs to predict the next observable result.
3. **Localize residual:** identify which predictions failed and which dependency frontier could explain the error.
4. **Generate hypotheses:** produce a bounded set of typed local edits—new primitive, changed parameter, split regime, or alternate composition.
5. **Choose a discriminating experiment:** select an input or intervention that maximizes disagreement among plausible hypotheses per unit cost.
6. **Verify:** run the experiment and eliminate inconsistent hypotheses. Keep multiple candidates until evidence distinguishes them.
7. **Compress:** promote a reusable procedure only when it reduces total description length across independent tasks and survives held-out tests.
8. **Execute:** use the cheapest exact/verified implementation that meets the task contract; otherwise abstain or fall back.
9. **Revise:** preserve prior versions and evidence so a later counterexample can retract or supersede an abstraction without corrupting raw memory.

### Why this may be worth testing

It directly targets the observed weaknesses:
- retains alternative hypotheses instead of committing to the first shortest program;
- spends examples on distinguishing hypotheses rather than passive random sampling;
- separates prediction error from causal/mechanism claims;
- makes updates local where dependencies are sparse;
- prevents a compressed abstraction from overwriting exact evidence;
- requires reuse to pay for its discovery and maintenance cost.

### Falsification

Reject or redesign CPPG if it cannot beat the best direct algorithm/synthesis baseline on at least two structurally distinct held-out task families at matched correctness, total information budget, and total compute—or if its search, bookkeeping, and memory costs erase the savings.

## 6. Required next programme: stop expanding demos; establish an integrated core

### Stage A — Repository and interface stabilization
- Keep `research/nra_event` experiments isolated until their assumptions and contracts are explicit.
- Define one typed observation, hypothesis, program, memory-record, prediction, residual, and verification interface.
- Separate raw evidence, learned abstractions, procedural programs, and disposable caches.
- Add deterministic serialization, provenance, versioning, invalidation, and replay.

### Stage B — Fix the highest-risk mechanisms
1. Finish and audit the variance-aware contextual validation workflow; add multiple-candidate error control and heavy-tail calibration.
2. Rework program induction with typed grammar pruning, partial execution, equivalence classes, bounded candidate sets, and counterexample-guided refinement.
3. Benchmark event kernels against CSR/native baselines with full process RSS and build/update costs; do not use Python object graphs as the assumed final substrate.
4. Keep planner routing disabled until it beats the best fixed backend on shifted workloads.
5. Add stochastic/noisy finite-state tasks and compare with established automata-learning methods.

### Stage C — Three decisive public task families
Pre-register:
- algorithmic transformation/composition tasks with unseen compositions;
- relational/state-transition tasks with partial observations and interventions;
- a real public sequential or structured-data task.

For each, compare:
- direct/optimized conventional algorithm;
- program synthesis or symbolic baseline;
- small neural baseline (MLP/GRU/Transformer as task-appropriate);
- SSM/recurrent baseline for sequential tasks;
- each NRA component ablation;
- integrated CPPG/NRA.

Keep final tasks sealed. Use matched data, compute, tuning budgets, correctness, and hardware.

### Stage D — Full cost and quality report
Record end-to-end:
- discovery/training and experiment-selection cost;
- conversion/compilation and warm-up;
- inference latency median and p95;
- throughput;
- peak process RSS and persistent bytes;
- update/retraining cost;
- error, exactness, coverage, calibration, and abstention;
- energy only with a documented measurement method;
- break-even reuse at 1, 10, 100, and 1,000 executions.

### Stage E — Language-model ambition, only after core evidence
A small language model comparison is a separate high bar. Test a compact neural model and a hybrid symbolic/memory system on language tasks requiring exact retrieval, compositional generalization, multi-step reasoning, and free-form generation. A symbolic engine may solve exact subproblems but cannot be credited with language generation it does not perform. Report quality and total training/inference cost, not parameter count alone.

## 7. Current workflow status and evidence boundary

At audit time:
- the repository test workflow for revision `3e7b6bd` had completed successfully;
- the main NRA primitive workflow was still running at contextual held-out validation;
- the library-controls workflow was still running at residual-drift detection.

A successful test workflow means the checked tests passed. It does not imply the research hypotheses passed. Results from unfinished steps must not be cited as completed evidence.

## 8. Final decision

The current evidence does not justify saying NRA is a better general architecture than Transformers or conventional algorithms. It does justify continuing a focused research programme around reusable executable structure, predictive residuals, explicit memory, active hypothesis discrimination, and resource-aware execution.

The immediate priority is **integration plus falsification**, not another large set of disconnected synthetic benchmarks. A new mechanism earns promotion only when it beats strong baselines on held-out public tasks with complete cost accounting and survives independent reproduction.
