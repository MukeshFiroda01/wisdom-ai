# Behavior-Normalized Version Spaces: Design and Falsification Plan

**Status:** proposed follow-up experiment; not implemented or validated.
**Depends on:** active version-space synthesis pilot.
**Purpose:** test whether syntax multiplicity distorts active query selection.

## 1. Problem

The current active learner assigns one vote to every syntactic program in its bounded grammar. This creates an implicit prior over behaviors: a behavior represented by 20 syntax trees receives 20 times the mass of a behavior represented by one tree, even if both are equally plausible explanations of the observations.

The current query score,
\[
S_{program}(x)=\sum_z |B_z(x)|^2,
\]
therefore optimizes disagreement under a uniform-over-programs prior, not a uniform-over-distinct-behaviors prior.

This is not automatically wrong. Program multiplicity may encode a useful inductive bias. The experiment must compare alternatives rather than declare one prior universally correct.

## 2. Three policies to compare

1. **Program-uniform (existing):** every exact-fit syntax tree receives equal weight.
2. **Behavior-class uniform:** group programs by their output signature over a declared finite probe set; each signature class receives equal total weight. Query scores use class counts, not program counts.
3. **MDL-weighted behavior:** assign each program a predeclared description-length weight, aggregate weights by observed behavior signature, and select the query minimizing expected posterior mass concentration.

For policy 2, the signature is only a finite observational equivalence relation. It must never be described as semantic equivalence over the full input domain. Two programs that collide on the probe set may diverge elsewhere.

## 3. Query objective

For weighted hypotheses with weights w(p), define:
\[
W_z(x)=\sum_{p:p(x)=z}w(p),\qquad
S_w(x)=\sum_z W_z(x)^2.
\]
Select the available x minimizing S_w(x), with deterministic tie-breaking.

The implementation must report:
- number of syntax programs;
- number of distinct observed signatures;
- signature probe-set size and generation seed;
- candidate evaluations and signature computations;
- query-selection wall time and total wall time;
- oracle calls, held-out exactness, and finite-pool unresolved rate.

## 4. Experimental controls

- Keep the same target tasks, train/query/held-out partitions, oracle, and query budget across policies.
- Do not let held-out inputs enter signature construction or query selection.
- Include grammars with deliberately redundant encodings and grammars with few/no redundant encodings.
- Include two-operator compositions, not only single-operator targets.
- Include grammar misspecification, noise, and adversarial finite-pool aliasing.
- Run at least 10 fixed seeds and publish all per-seed outcomes.
- Compare query reduction and complete computation cost. Signature computation can cost more than the oracle calls it saves.

## 5. Falsification criteria

Reject behavior normalization as an improvement if it:
- lowers query count but reduces held-out exactness;
- only wins when the probe set leaks target or held-out information;
- increases total compute or memory enough to erase oracle savings;
- is unstable to probe-set seed or task-family changes;
- mistakes finite signature collisions for global equivalence.

Do not replace the existing policy by default unless the normalized policy improves the predeclared end-to-end objective across at least two independent task families.

## 6. Scientific boundary

Behavioral quotienting, minimum-description-length priors, and active version-space query selection are established ideas. This document proposes a controlled combination and evaluation for the repository's finite DSL. It makes no claim of a new learning theory or a superior general-purpose architecture.
