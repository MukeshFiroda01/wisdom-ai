# G3 source-level semantic-equivalence audit — 2026-12-23

## Scope
Inspected the bounded program-induction implementation at the G3 base commit
`f42c4d1cce53764ffc7c3cda89507dfc00444191`:

- `research/nra_event/program_induction.py`
- `research/nra_event/benchmark_program_induction.py`
- `tests/research/test_nra_event_program_induction.py`

This is a source audit, not a new benchmark run. It does not change any gate threshold or status.

## Verified implementation properties

1. The operator vocabulary is fixed in source to nine functions:
   `reverse`, `sort`, `rotate_left`, `add_one`, `add_two`, `negate`,
   `keep_even`, `keep_odd`, and `unique`.
2. Synthesis performs breadth-first enumeration of syntactic operator tuples
   up to `max_depth`; it returns the first candidate matching every supplied
   training example.
3. The synthesizer does not discover new primitive definitions. It selects
   compositions from the supplied vocabulary.
4. It does not perform semantic-equivalence canonicalization or quotient the
   search space by equivalent programs. It does not prove that a returned
   program is the unique or semantically simplest implementation.
5. The benchmark uses synthetic tasks generated from the same nine operators,
   with six demonstrations by default and 20 held-out inputs per task.
6. The unit tests establish a few concrete examples and shortest syntactic
   search behavior; they do not establish global semantic equivalence.

## Concrete semantic redundancy

The grammar contains at least one exact algebraic redundancy over all integer
tuples:

- `add_one(add_one(x)) == add_two(x)` for every finite integer tuple `x`.

Therefore, distinct syntactic programs can denote the same total function.
Finite demonstration or probe agreement cannot distinguish these programs.
This is not a failure of the bounded composition result; it means syntactic
candidate counts and novelty must not be reported as semantic novelty.

Other identities should be checked only with explicit domain and precondition
semantics. For example, parity filters, sorting, reversal, rotation, and
deduplication have edge cases involving empty and singleton sequences,
duplicates, negative integers, and composition order.

## Required reporting and tests

- Report syntactic program count separately from unique semantic functions.
- Add an explicit identity test for the `add_one ∘ add_one` / `add_two`
  equivalence and retain it as a regression fixture.
- For finite bounded input domains, exhaustively enumerate all inputs in the
  declared domain and compare programs extensionally.
- For unbounded integer-tuple semantics, use sound algebraic reasoning or a
  suitable proof procedure for the supported operators. If a proof is
  unavailable or times out, report `unknown`, not equivalent.
- Include empty, singleton, duplicate-containing, negative, zero, and
  boundary-length inputs in the semantic test suite.
- Preserve the existing G3 claim narrowly: successful composition within the
  bounded supplied nine-operator DSL. Do not claim open-ended primitive
  discovery or globally proven semantic novelty.

## Gate interpretation

The bounded G3 pass remains valid within its declared grammar and tested
protocol. This audit narrows the interpretation: the current synthesizer is
a fixed-vocabulary enumerative composition baseline, not a primitive-discovery
system, and finite probes do not establish global semantic equivalence.
No gate status is upgraded or downgraded by this source audit.
