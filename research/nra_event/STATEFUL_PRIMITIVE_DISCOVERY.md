# Stateful primitive discovery

## Research question

Can NRA infer a compact mechanism with hidden state from event/output histories, then predict unseen event sequences? This is a stronger test than fitting a static mapping because the same event can produce different outputs depending on the history.

## Method

The learner receives reset-to-reset traces of integer events and integer outputs. It builds a prefix-tree transducer, then applies red/blue RPNI-style state merging, attempting to merge frontier states into established states only when their observed transitions are compatible. Recursive transition constraints are checked transactionally: a failed merge is discarded without corrupting the current model. The final machine is serialized in deterministic breadth-first order.

Unknown transitions are not guessed. Applying a sequence containing an unobserved transition returns None.

## Tests and benchmark

Tests use a hidden three-state modular event process, including longer sequences held out from training. The benchmark generates small deterministic modular machines, measures discovery time and exact held-out sequence predictions, and reports inferred state counts.

## Important limitations

- This is a classical finite-state transducer / automata-learning problem, not a new theory of intelligence.
- Greedy state merging can depend on sample coverage and merge order; finite demonstrations do not identify arbitrary hidden machines.
- The synthetic generator is deliberately constrained and must not be treated as a representative real-world workload.
- The benchmark does not measure energy, memory footprint, or end-to-end application latency.
- It is not a comparison against optimized active automata learning, RPNI variants, or neural sequence models yet.

## Falsification criteria

Reject the current approach if it fails held-out sequences, needs substantially more data than classical automata-learning baselines, or costs more to infer and execute than a conventional compact state machine. A positive result only establishes recovery on the tested task family.
