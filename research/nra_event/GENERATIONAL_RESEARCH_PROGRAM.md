# NRA Generational Research Program

**Status:** research charter and falsifiable experimental program; not a claim of a new intelligence paradigm.
**Scope:** discover whether useful intelligent behaviour can be achieved with substantially less repeated dense numerical computation than conventional neural sequence models, and identify where such approaches fail.

## 1. The actual research question

Can we build a learning system whose primary computational substrate is not repeated dense matrix multiplication over token sequences, but a combination of:

- persistent, revisable internal state;
- sparse event-triggered updates;
- compositional executable structures;
- predictive world models;
- associative and distributed representations;
- causal and counterfactual models;
- online learning from prediction error and interaction;
- algorithm selection based on expected information gain and resource cost?

The target is not to ban matrix multiplication by decree. Dense linear algebra is an excellent primitive for some workloads. The target is to establish when it is unnecessary, replaceable, or wasteful, and to discover new primitives that scale better for reasoning, adaptation, memory, and action.

## 2. Core hypothesis: intelligence as adaptive model construction

**H1 — Constructive intelligence.** Instead of encoding every capability only in fixed weights, an agent can build and revise compact models, programs, abstractions, and procedures from experience. A new task should often require composing/revising existing structures rather than running a huge generic network again.

**H2 — Event-driven computation.** If the world or query changes only in a small region, the agent should update only the affected state. Cost should scale with the change frontier where possible, not the full state size.

**H3 — Predictive residual computation.** The system should predict what remains unchanged, spend compute on prediction errors and uncertainty, and stop when expected value of further computation is below its cost.

**H4 — Multiple representations.** No single representation should be forced onto every problem. Symbolic programs, relational graphs, dense vectors, hypervectors, recurrent state, causal models, and raw sensory encoders should compete and interoperate through explicit contracts.

**H5 — Algorithmic transfer.** A learned abstraction or procedure should transfer to novel entities, compositions, lengths, and task variants—not merely interpolate within the training distribution.

These are hypotheses, not established facts. Each has a direct falsification test below.

## 3. Candidate paradigms to test independently

| Family | Candidate mechanism | Potential advantage | Main failure risk |
|---|---|---|---|
| Program induction / synthesis | Search over typed executable primitives; infer reusable procedures | Compositionality, compact execution, verification | Search explosion; brittle primitives |
| Neuro-symbolic reasoning | Learned grounding + explicit rules/constraints | Exactness and inspectable reasoning | Grounding errors; weak perception |
| Predictive processing | Predict latent next state; compute residuals only | Avoid recomputing predictable state | Model error compounds |
| Causal models | Structural equations, interventions, counterfactuals | Transfer under interventions | Causal discovery is underdetermined |
| HDC / VSA | Bind, bundle, permute, similarity-based retrieval | Compact, robust associative operations | High dimensions; weak fine-grained precision |
| Fast weights / associative memory | Write/read temporary learned state | Rapid adaptation without full retraining | Interference and capacity limits |
| State-space / recurrent systems | Update compact state over sequences | Linear-time sequence processing | Hidden state may lose precise recall |
| Event-driven sparse systems | Propagate deltas through affected dependencies | Efficient incremental updates | Python overhead; dense activity regimes |
| Graph algorithms | Relation composition, path search, constraint propagation | Exact relational structure | Graph growth and incomplete knowledge |
| Probabilistic programs | Explicit uncertainty + stochastic inference | Calibrated alternatives and uncertainty | Inference cost |
| Evolutionary / population search | Evolve programs, circuits, representations | Discover non-gradient solutions | Expensive search; reproducibility |
| Cellular / self-organising systems | Local update rules create global structure | Emergent adaptation and repair | Hard to control and verify |
| Reservoir / liquid systems | Fixed or adaptive dynamics with simple readout | Cheap temporal processing | Limited controllable memory |
| Information-theoretic coding | Minimum description length, compression, sufficient statistics | Find reusable structure and reduce state | Compression can discard task-relevant detail |

No family receives a free pass. Compare each with strong classical ML, optimized sparse/dense kernels, and suitable neural baselines.

## 4. A candidate architecture to investigate — not assume

A **predictive, compositional, event-driven machine** would have these cooperating subsystems:

1. **Grounding:** convert observations into candidate entities, events, relations, and uncertain percepts.
2. **World state:** maintain a revisable structured state with explicit time, provenance, uncertainty, and causal dependencies.
3. **Predictor:** forecast state changes and expected observations.
4. **Residual detector:** compare prediction with observation and identify the smallest affected region.
5. **Abstraction builder:** compress repeated structures into reusable concepts, procedures, and programs.
6. **Planner / program synthesizer:** compose known operators or search for a new procedure when no known one works.
7. **Execution router:** choose symbolic, graph, associative, recurrent, dense, or sparse execution based on measured workload and quality constraints.
8. **Verifier:** test predicted outcomes, constraints, invariants, and counterexamples.
9. **Memory manager:** distinguish working state, episodic traces, semantic abstractions, procedural knowledge, and cached computations.
10. **Learning controller:** update the model from prediction error, interventions, feedback, and verified outcomes.

The key research claim would be that these components form a coherent learning-and-computation loop—not simply a collection of tools around an LLM.

## 5. Experimental ladder

### Track A — Algorithmic reasoning without a language model

Build procedurally generated tasks with hidden rules and held-out compositions:
- list and graph transformations;
- relational composition and transitive closure;
- variable binding and substitution;
- arithmetic algorithms and modular reasoning;
- planning with preconditions/effects;
- program induction from input/output examples;
- multi-step state tracking and repair after unexpected events.

Measure exact success, program length, search nodes, operations, memory, and latency. Hold out primitive combinations, entity names, sequence lengths, and rule depths.

**Falsification:** if the system only succeeds on familiar templates or requires hand-written task-specific rules, it has not learned general procedures.

### Track B — Predictive state and sparse residual updates

Generate dynamic environments where most state remains unchanged between observations. Compare:
- full recomputation;
- incremental dependency propagation;
- event-driven updates;
- predictive residual updates;
- optimized CSR / dense kernels;
- learned update policies.

Measure total lifecycle cost, including model construction, update propagation, verification, cache invalidation, and memory. Vary changed-state fraction from near zero to near one.

**Falsification:** if prediction overhead, dependency maintenance, or error correction costs more than recomputation, the method loses.

### Track C — Representation competition

For identical tasks and information:
- symbolic graph / executable program;
- HDC/VSA;
- sparse distributed code;
- dense learned embeddings;
- recurrent state-space;
- hybrid representations.

Match memory budgets and training data. Count encoding and decoding costs. Test compositional generalization and noisy inputs, not only in-distribution accuracy.

**Falsification:** if the alternative only wins after excluding encoding, decoding, or memory overhead, it is not a real efficiency gain.

### Track D — Learning without global backpropagation

Compare:
- local prediction-error updates;
- Hebbian / correlation learning;
- evolutionary program search;
- Bayesian updates;
- differentiable program induction;
- gradient-trained small neural models;
- hybrid local + gradient learning.

Test few-shot adaptation, catastrophic interference, retention, and energy/operation cost.

**Falsification:** if adaptation is fast but retention, calibration, or transfer collapses, it is not a viable replacement.

### Track E — Causal and counterfactual world models

Train on environments with interventions and hidden causal structure. Test:
- observational prediction;
- intervention prediction;
- counterfactual consistency;
- transfer after causal mechanism changes;
- recovery after an unexpected event.

Compare causal models against correlation-only predictors and neural sequence baselines.

**Falsification:** if causal structure is not identifiable from the supplied evidence, the system must represent uncertainty rather than invent a causal graph.

### Track F — Open-ended abstraction growth

Feed a stream of related but non-identical tasks. Require the agent to:
- detect recurring structure;
- create a reusable abstraction;
- use it in a held-out composition;
- revise or split it when counterexamples arrive;
- avoid unbounded memory growth.

Measure abstraction utility, description length, reuse count, revision cost, false abstractions, and retention.

**Falsification:** if the abstraction library grows without bound, or abstractions overfit and resist correction, it fails.

## 6. Mandatory baselines and controls

Every experiment must compare against the strongest appropriate baseline, not an intentionally weak Python loop:
- optimized NumPy/BLAS and SciPy sparse;
- compiled native kernels where appropriate;
- classical algorithms and data structures;
- small neural networks trained to convergence;
- suitable transformer/SSM baselines where sequence learning is relevant;
- retrieval, memoization, and caching controls;
- ablations for every proposed component.

Same task, data, split, hardware, precision, memory budget, and output contract. Report multiple seeds and confidence intervals. Separate training/build/compile/warmup/update/query/verification/end-to-end costs.

## 7. Scorecard — no single speed number

For each model and task report:

- task success / exactness / calibration;
- out-of-distribution and compositional generalization;
- sample efficiency and adaptation time;
- cold-start and warm latency (median, p95, p99);
- peak process RSS and persistent memory;
- bytes moved and intermediate-state size;
- operations or a clearly stated proxy;
- energy when measurable;
- training and construction cost;
- update, deletion, revision, and recovery cost;
- amortization point over realistic workload traces;
- failure cases and assumptions.

A speedup is meaningful only at matched quality and with all relevant lifecycle costs included.

## 8. What counts as a genuine breakthrough

A result is a breakthrough candidate only if it:
1. solves a meaningful task family, not one cherry-picked example;
2. transfers to held-out compositions and distribution shifts;
3. beats strong baselines at matched quality;
4. reduces end-to-end compute, memory, or energy by a substantial margin;
5. retains its advantage after construction, encoding, decoding, verification, and updates;
6. is independently reproducible;
7. has a clear theoretical explanation for why the scaling behaviour differs.

A narrow 10x microbenchmark is useful evidence for a primitive, not evidence of general intelligence or a new foundation architecture.

## 9. Immediate priority order

1. **Program induction + compositional generalization:** strongest route to test whether reusable procedures can replace repeated pattern inference on algorithmic tasks.
2. **Predictive residual computation + event-driven state:** strongest route to reduce repeated work in persistent environments.
3. **Causal world models + counterfactual verification:** strongest route beyond pattern matching toward intervention-aware models.
4. **HDC/VSA and fast associative memory:** test alternative representation and retrieval costs fairly.
5. **Local learning and abstraction formation:** test whether the system can improve online without global weight updates.
6. **Unified controller:** only after individual tracks demonstrate independent value; do not prematurely combine weak components.

## 10. Current evidence boundary

Previous NRA prototypes have demonstrated useful engineering observations, not a new intelligence paradigm:
- incremental updates can win when changes are sparse, but lose at high change rates;
- optimized CSR beat the Python event implementation in the measured activation cases;
- a compiled event kernel only beat CSR in a narrow low-change regime;
- low-rank approximations did not repay construction cost in the tested workloads;
- a learned backend selector did not beat fixed CSR;
- a naive KB query planner was only useful for a narrow query shape;
- graph caches had build-cost and LRU-semantic problems.

These negative results should guide the next experiments. They are not failures to hide; they prevent us from building the architecture around false assumptions.

## 11. Research integrity rules

- Do not call the system AGI, conscious, or a transformer replacement based on component benchmarks.
- Do not integrate a research primitive into WISDOM production until parity, lifecycle, memory, and workload tests pass.
- Do not use a language model's answer as ground truth for reasoning benchmarks.
- Keep all research changes on this branch until explicitly approved.
- Preserve failed hypotheses and negative results.
- Never optimize a proxy metric while silently degrading task quality.

## Selected starting literature

- Neuro-symbolic agentic AI survey (2026): https://doi.org/10.1016/j.cosrev.2026.100902
- Task-directed neuro-symbolic survey (IJCAI 2025): https://www.ijcai.org/proceedings/2025/1157
- Neuro-symbolic program synthesis overview: https://www.cs.utexas.edu/~swarat/pubs/ns-handbook-2025.pdf
- Hyperdimensional computing survey (2024): https://doi.org/10.1186/s40537-024-01010-8
- Differential Dataflow: https://www.microsoft.com/en-us/research/publication/differential-dataflow/
- Mamba / selective state spaces: https://arxiv.org/abs/2312.00752
- Generalization in neural networks survey (2025): https://doi.org/10.1016/j.neucom.2024.128701
