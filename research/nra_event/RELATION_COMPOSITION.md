# Data-driven relation composition

This experiment asks whether NRA can infer a reusable relation-composition rule
from examples and apply it to entities never seen during training.

## Mechanism

The learner receives only observed triples (subject, relation, object).
It enumerates observed two-edge paths, counts which direct relation (if any)
connects each path's endpoints, and induces a rule mapping
(relation_1, relation_2) to relation_target when support and confidence
thresholds are met. Relation names have no built-in meaning and no rule is preloaded.

At prediction time, the learner receives the two relation labels and returns
the induced target relation, or no prediction if no rule passed its thresholds.
The caller can apply that rule to a new pair of entities connected by the
corresponding two-edge path.

## Current tests

- Rule is absent before fitting and learned from repeated examples.
- The learned relation composition transfers to held-out entity names.
- A composition without supporting target facts is rejected.
- An ambiguous composition below the confidence threshold is rejected.
- Invalid thresholds are rejected.

## Limitations and next evaluation

This is an early symbolic rule-induction experiment, not evidence of general
intelligence or causal understanding. It learns from a deliberately small
synthetic setting. It currently uses closed-world absence of an observed
endpoint relation as negative evidence, so incomplete graphs can produce
misleading confidence. It does not yet model uncertainty in edge observations,
multiple simultaneous target relations, temporal changes, or rule revision.

Next add a generated benchmark with disjoint train/test entity sets, balanced
positive and negative held-out queries, noisy/missing edges, distribution
shift, and comparisons against direct-edge lookup, generic two-hop reachability,
and a small learned neural baseline. Report precision, recall, calibration,
coverage, and runtime. Do not count entity overlap or rule names as held-out
generalization.