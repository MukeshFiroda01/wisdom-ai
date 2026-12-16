# NRA theory landscape and falsifiable research map

## Scope

There is no finite list of "all possible" mathematics or AI theories. This map covers the major established families that could plausibly reduce computation, memory, data, latency, or energy in a learning/reasoning system. It is a research index, not a claim that NRA has beaten any of them.

For each candidate, ask:
1. What exact computational problem does it solve?
2. What are its asymptotic time, memory, communication, and update costs?
3. What assumptions make the savings possible?
4. What accuracy, robustness, or expressivity is lost?
5. Can it be combined with an existing method?
6. What is the strongest optimized baseline on the same hardware?

## A. Mathematics and algorithms

| Family | Core ideas | Potential leverage | Main failure mode / fair baseline |
|---|---|---|---|
| Linear algebra | sparsity, low rank, matrix factorization, tensor decompositions, block structure | avoid computing or storing redundant dimensions | compare BLAS/LAPACK, sparse kernels, randomized SVD; rank truncation can lose signal |
| Randomized numerical linear algebra | sketching, CountSketch, Johnson–Lindenstrauss, randomized range finding | approximate large operations with smaller projections | quantify error and seed variance against exact computation |
| Numerical optimization | SGD, coordinate descent, proximal methods, mirror descent, second-order methods, quasi-Newton, natural gradient | update only useful parameters or directions | convergence rate may worsen; compare wall-clock-to-quality, not steps |
| Convex optimization | sparsity-inducing L1, group lasso, structured regularization, duality | force compact representations | optimization overhead and underfitting |
| Graph algorithms | BFS/DFS, reachability, dynamic connectivity, graph sparsification, personalized PageRank, incremental graph algorithms | local updates and bounded-neighborhood reasoning | graph churn, worst-case expansion, CSR/graph-library baselines |
| Streaming algorithms | sketches, Bloom filters, Count-Min, HyperLogLog, reservoir sampling | bounded memory over unbounded streams | false positives/approximation; compare exact state where feasible |
| Databases and incremental computation | materialized views, differential dataflow, incremental view maintenance, query plans | recompute only outputs affected by changed facts | update fan-out and bookkeeping can exceed recomputation |
| Information theory | entropy, mutual information, rate-distortion, minimum description length, sufficient statistics | retain only information relevant to a task | task relevance is unknown; compression can discard future-useful information |
| Coding and compression | arithmetic coding, predictive coding, quantization, entropy coding, product quantization | reduce model/state storage and bandwidth | decode cost and accuracy degradation |
| Probability and statistics | Bayesian inference, variational methods, sequential tests, particle filters, uncertainty calibration | defer computation until uncertainty demands it | posterior approximation and calibration errors |
| Control and decision theory | dynamic programming, model predictive control, bandits, POMDPs | plan only over relevant state/action horizons | state explosion and model mismatch |
| Dynamical systems | state-space models, attractors, stability, Koopman operators, reservoir dynamics | compact temporal state instead of full history | limited expressivity or expensive state estimation |
| Geometry | manifolds, metric learning, hyperbolic embeddings, optimal transport | exploit low-dimensional or hierarchical structure | geometry may not match the data |
| Logic and algebra | Boolean algebra, semirings, relation algebra, category/compositional structure, SAT/SMT | exact symbolic operations and reusable composition | combinatorial search and brittle representations |
| Complexity theory | circuit complexity, communication complexity, parameterized complexity, fine-grained lower bounds | identify what cannot be improved and where assumptions matter | lower bounds often apply to restricted problem formulations |

## B. Machine learning and deep learning

| Family | Core ideas | Potential leverage | Main failure mode / fair baseline |
|---|---|---|---|
| Classical ML | linear/logistic models, SVMs, trees, random forests, boosting, k-NN, naive Bayes | strong task-specific accuracy at low cost | compare calibrated accuracy, latency, and memory; no assumption deep learning is needed |
| Kernel methods | kernels, random Fourier features, Nyström approximation | nonlinear learning without huge neural nets | kernel matrix scaling and approximation error |
| Sparse coding | dictionary learning, matching pursuit, sparse autoencoders | activate a small number of latent features | sparse inference can itself be expensive |
| Associative memory | Hopfield networks, modern Hopfield, content-addressable memory | retrieve relevant stored patterns without full sequence processing | capacity, interference, retrieval cost |
| Hyperdimensional computing / VSA | binary or bipolar hypervectors, binding, bundling, permutation | cheap symbolic composition, robust low-precision operations | dimension requirements, collisions, task-dependent accuracy |
| Reservoir computing | echo-state networks, liquid state machines | train readout rather than all recurrent weights | reservoir size and task-specific performance |
| Spiking neural networks | event-triggered spikes, temporal coding, neuromorphic execution | sparse event-driven compute | simulation overhead on conventional CPUs; hardware dependence |
| Predictive coding | prediction-error messages, hierarchical correction | process residual surprises rather than all signals | equivalence to backprop/attention and convergence are unsettled |
| Energy-based models | Hopfield/EBM objectives, score matching, contrastive learning | iterative settling and reusable energy landscapes | inference may require many costly iterations |
| Bayesian neural networks | posterior weights, uncertainty-aware prediction | spend extra compute only on ambiguous cases | posterior cost and calibration |
| Mixture of experts | routing, conditional computation, sparse experts | activate a small subset of model capacity | router overhead, load imbalance, expert communication |
| Attention variants | sparse/local, linear/kernel, low-rank, Nyström, grouped-query, multi-query, FlashAttention | reduce pairwise interaction, KV memory, or memory traffic | quality loss or hardware-dependent speed |
| State-space sequence models | SSMs, selective SSMs, convolutional/recurrent formulations | linear sequence scaling and compact recurrent state | task/length-dependent comparison with optimized attention |
| Recurrent and fast-weight models | recurrence, fast weights, delta rules, external memory | reuse state instead of recomputing full context | serial latency and state drift |
| Graph neural networks | message passing, graph attention, graph transformers | local relational computation | over-smoothing, oversquashing, high-degree nodes |
| Self-supervised learning | contrastive, masked prediction, predictive objectives | reduce label requirements | pretraining compute and representation transfer |
| Continual learning | replay, regularization, modular growth, dynamic expansion | learn updates without full retraining | catastrophic forgetting and memory growth |
| Transfer/meta-learning | adapters, LoRA, hypernetworks, few-shot adaptation | adapt a small parameter subset | base model still carries large cost |
| Quantization/distillation/pruning | low-bit weights, teacher-student, structured pruning | shrink model and inference cost | quality and hardware kernel effects |
| Retrieval-augmented systems | indexes, caching, routing, symbolic retrieval | externalize knowledge and avoid repeated generation | retrieval recall, index maintenance, context cost |
| Program synthesis / neuro-symbolic AI | search, constraints, learned heuristics, symbolic execution | exact reusable programs for recurring tasks | search explosion and brittle interfaces |

## C. Cognitive and less conventional computational ideas

- Global workspace and blackboard architectures: share only selected information across specialist processes.
- Predictive processing and active inference: allocate sensing and computation according to prediction error and expected information gain.
- Embodied/grounded learning: learn from action consequences rather than static text alone.
- Causal inference: structural causal models, interventions, counterfactuals; distinguish correlation from mechanism.
- Compositional generalization: reuse primitives and relations in unseen combinations.
- Developmental learning: incremental concept formation and curriculum from simple interactions.
- Artificial life and cellular automata: local rules, emergence, self-organization; test whether global behavior is useful and controllable.
- Evolutionary computation: genetic algorithms, evolution strategies, neuroevolution; useful for non-differentiable search but often sample-hungry.
- Swarm intelligence: stigmergy, ant-colony methods, distributed coordination; communication and convergence costs matter.
- Analog/in-memory/neuromorphic computing: move computation to where state lives; evaluate actual hardware energy and precision.

## D. High-priority candidates for NRA

Priority is based on compatibility with the current WISDOM symbolic KB, potential to reduce repeated work, and ability to falsify claims cheaply—not on novelty.

1. **Incremental computation + differential dataflow:** propagate only consequences of fact insertions, deletions, and confidence changes. Compare with recomputation and CSR.
2. **Information-theoretic routing:** estimate expected value of a computation and invoke only the cheapest sufficient module; escalate when uncertainty remains.
3. **Compositional relation algebra:** cache reusable relation compositions, with provenance and contradiction handling.
4. **Predictive coding / residual computation:** compute corrections when prediction error crosses a calibrated threshold.
5. **Hyperdimensional/VSA memory:** test low-precision symbolic binding and retrieval against hash indexes, embeddings, and exact KB queries.
6. **Sparse coding / dictionary learning:** test whether concepts can be represented by a small active set without loss on held-out combinations.
7. **Causal and counterfactual models:** distinguish true causal inference from pattern chaining; use interventions on synthetic structural causal models.
8. **State-space and fast-weight memory:** compactly maintain temporal state and compare with storing/re-reading full histories.
9. **Randomized sketches and low-rank methods:** compress large relation and feature structures with explicit error bounds.
10. **Mixture-of-computation / algorithm selection:** choose symbolic, sparse, dense, retrieval, or learned modules by predicted cost and confidence.

## E. Mandatory scorecard

Every candidate must report:
- exact task and train/test split;
- correctness/quality metric and confidence intervals;
- build, update, query, and end-to-end wall time;
- peak RSS and persistent memory, not just array payload;
- energy if measurable on identical hardware;
- number of operations/edges/tokens actually processed;
- amortization over realistic repeated workloads;
- baseline implementation and library/hardware versions;
- failure cases and theoretical assumptions.

A candidate only "wins" if it matches or improves task quality and reduces at least one resource without hiding costs in preprocessing, index construction, compilation, or memory. A universal architecture claim requires broad tasks and independent replication. Until then, claims remain workload-specific.


## F. Starting literature (not an exhaustive bibliography)

- Efficient attention taxonomy (hardware-efficient, sparse, compact/KV-cache, linear): https://attention-survey.github.io/files/Attention_Survey.pdf
- Hyperdimensional computing / vector symbolic architectures survey: https://doi.org/10.1145/3538531
- Hyperdimensional computing as stochastic computation and symbolic AI: https://doi.org/10.1186/s40537-024-01010-8
- Differential Dataflow, including nested iterative computations and dynamic graph workloads: https://www.microsoft.com/en-us/research/publication/differential-dataflow/
- Dynamic graph processing survey: https://doi.org/10.3390/app15116003
- Dynamic graph query maintenance and memory trade-offs: https://www.vldb.org/pvldb/vol15/p3186-ammar.pdf
