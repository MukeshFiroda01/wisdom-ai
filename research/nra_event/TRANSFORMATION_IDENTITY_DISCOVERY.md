# Finite-domain transformation identity discovery

This experiment compares adaptive representative comparison with generator-table reconstruction.

Generator-table reconstruction queries each primitive generator on every state once, then composes candidate words locally. For alphabet size *m* and known finite domain size *n*, this requires exactly *m n* oracle calls. It is an information-efficient finite-domain baseline, not a novel learning algorithm. It trades oracle calls for full table storage and local composition.

The benchmark checks exact agreement between the identity partitions discovered by the adaptive and table methods.

## Limits
- The full finite state domain and generator alphabet must be known.
- Equivalence is exact only on that domain.
- Candidate words are bounded by maximum length.
- Continuous/infinite states, hidden state, noise, and unknown observation semantics are not addressed.
- Wall-clock results depend on implementation and hardware.

## Next challenge
Move to symbolic predicates and compact rule discovery where full state enumeration is impossible. Compare with neural sequence and state-space models under matched observation budgets and held-out compositions.
