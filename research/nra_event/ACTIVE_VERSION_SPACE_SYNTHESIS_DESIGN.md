# Active Version-Space Synthesis: Design and Falsification Plan

**Status:** implementation added; CI and benchmark pending.  
**Scope:** finite known DSL, exact deterministic input/output examples.  
**Not claimed:** formal verification, open-ended primitive invention, or scientific novelty.

## 1. Why this experiment exists

The existing `counterexample_guided.py` repeatedly calls a first-fit synthesizer. That synthesizer returns the first shortest program consistent with current examples. The verifier then scans a fixed list of candidate inputs until it finds a mismatch.

This is a valid simple CEGIS baseline, but it discards the alternative programs that also fit the evidence. As a result, the next query is chosen to falsify one current guess, not necessarily to distinguish the largest number of remaining explanations.

The new `active_version_space.py` retains all exact-fit programs in the bounded grammar and chooses the next oracle input based on how it partitions that set.

Active learning and counterexample-guided synthesis are established ideas. The contribution here is an inspectable implementation and a falsifiable comparison inside the NRA experimental DSL—not a claim to have invented active learning or CEGIS.

## 2. Formal definition

Let the bounded hypothesis class be:

\[
\mathcal{P}_d = \{p : p \text{ is an operator sequence of length } \leq d\}.
\]

Given observed examples \(D_t = \{(x_i,y_i)\}_{i=1}^t\), maintain the version space:

\[
V_t = \{p \in \mathcal{P}_d : p(x_i)=y_i \;\forall (x_i,y_i)\in D_t\}.
\]

For a candidate query input \(x\), each output \(z\) defines a bucket:

\[
B_z(x)=\{p\in V_t:p(x)=z\}.
\]

The implementation chooses the available query minimizing:

\[
S(x)=\sum_z |B_z(x)|^2.
\]

This is equivalent to maximizing the Gini-style disagreement of the current version space under a uniform prior over candidate programs. The oracle returns \(y^*=f(x)\), and the version space is filtered:

\[
V_{t+1}=\{p\in V_t:p(x)=y^*\}.
\]

A fixed-order version-space policy uses the first available input that splits the current version space. Both policies share the same enumerated candidates, query pool, and oracle.

## 3. Stop condition and honesty boundary

The algorithm stops when:
- no candidate remains (the grammar or initial observations are inconsistent with the oracle);
- the query budget is exhausted;
- or no remaining input in the supplied finite query pool separates candidate predictions.

The last condition means only *behavioral agreement on the finite query pool*. It is not a proof that candidates agree on all possible inputs. The result field is deliberately named `resolved_on_query_pool`, not `verified`.

The benchmark uses separate train, oracle-query, and held-out input partitions. Held-out examples are never queried during synthesis.

## 4. Current implementation

- `active_version_space.py`: candidate enumeration, active/fixed query selection, candidate filtering, query history, and finite-pool resolution flag.
- `test_nra_event_counterexample_guided.py`: checks spurious-candidate elimination, grammar mismatch, argument validation, finite-pool behavior, and a case where active selection uses fewer oracle queries than fixed order.
- `benchmark_active_version_space.py`: compares active and fixed-order query policies over 100 seeded synthetic one-operator tasks, with 2 training examples, 40 oracle-query candidates, 100 held-out examples, and a depth-2 hypothesis grammar.
- `.github/workflows/nra-research.yml`: runs the benchmark as part of the research workflow.

## 5. Predeclared acceptance criteria

The pilot is useful only if all conditions hold:

1. **Correctness:** active and fixed-order policies must have equal held-out exact-task counts, or active must be better. A reduction in queries cannot compensate for worse generalization.
2. **Query efficiency:** active policy must reduce mean oracle calls by at least 20% and improve or match median calls across the fixed seed.
3. **Cost accounting:** report enumeration time, query-selection time, total wall time, candidate evaluations, and oracle calls. Fewer oracle calls alone are not an end-to-end efficiency win.
4. **Coverage:** report how often the target is absent from the grammar, how often the pool cannot distinguish candidates, and how often the query budget is exhausted.
5. **Robustness:** repeat over at least 10 seeds and include two-operator compositions, noisy labels, larger candidate pools, and an independently generated grammar/task family before considering promotion.

Thresholds are project decision rules, not universal scientific standards. They must be frozen before the expanded evaluation.

## 6. Failure modes to test

- **Wrong grammar:** no exact-fit program exists; the system must report failure rather than hallucinate a solution.
- **Finite-pool aliasing:** distinct programs may agree on every supplied query input but diverge elsewhere.
- **Candidate multiplicity bias:** treating every syntax tree equally gives more prior mass to behaviors with many equivalent encodings. A future version should compare uniform-program and behavior-normalized query scores.
- **Search explosion:** exhaustive enumeration grows exponentially with depth and operator count. Active queries do not fix candidate-generation complexity.
- **Oracle cost:** query selection may be computationally more expensive than the oracle calls it saves.
- **Noise:** exact equality is brittle under stochastic or noisy systems. A probabilistic version needs likelihood-based filtering and calibrated confidence, not arbitrary tolerances.
- **Distribution shift:** the query pool may fail to contain discriminating inputs for the actual deployment distribution.

## 7. Next research steps if the pilot passes

1. Add behavior-normalized version spaces to reduce syntax multiplicity bias.
2. Add typed operator signatures and partial-execution pruning to reduce grammar search.
3. Add counterexample minimization so each oracle response yields a compact, informative constraint.
4. Add noisy-oracle posterior weighting and calibration controls.
5. Test two-operator compositions and compare with direct synthesis, existing CEGIS, and syntax-guided/SMT baselines under matched budgets.
6. Integrate the surviving learner into CPPG only behind an explicit interface; do not merge it into the main cognition path before independent validation.

## 8. Research grounding

- Alur et al., *Syntax-Guided Synthesis* (FMCAD 2013), frames synthesis as learning in a grammar-defined concept class and describes active example selection and CEGIS.
- Jha and Seshia, *A Theory of Formal Synthesis via Inductive Learning*, develops oracle-guided inductive synthesis and characterizes CEGIS.
- Gulwani, Polozov, and Singh, *Program Synthesis* (Foundations and Trends in Programming Languages, 2017), surveys synthesis methods and their practical challenges.

These references establish that the broad method family is known. The experiment must demonstrate a useful engineering or empirical improvement in a well-defined setting.
