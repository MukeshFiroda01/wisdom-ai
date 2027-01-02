# G2 `shack/synth` compatibility spike

**Reviewed:** 2027-01-01  
**Upstream repository:** https://github.com/shack/synth  
**Pinned upstream commit:** `556b529433d0f4b73c9cd5c05671528fa48458ed`  
**Decision:** compatible in principle for a narrow finite-demonstration, loop-free integer baseline; implementation and runtime compatibility remain unverified. Do not report a benchmark result from this source inspection.

## What was verified in upstream source

- The pinned tree contains an MIT `LICENSE` with copyright attributed to Sebastian Hack (2023). The license applies to the code, not automatically to benchmark datasets or NRA's own task sources.
- The Python API exposes `Spec`, `Task`, `Problem`, `synth_func_from_ops`, and `LenCegis`.
- `Task(spec, ops)` builds a synthesis `Problem` from a specification and an operator grammar.
- `Spec(name, phi, outputs, inputs, precond=True)` represents a constraint with a precondition. `Constraint.verify` checks the synthesized program against the symbolic constraint, and the CEGIS implementation can use counterexamples.
- The integer operator library `I.ops` includes negation, addition, subtraction, absolute value, multiplication, division, and modulo. This is broader than a minimal arithmetic grammar and includes partial operators with preconditions.
- The package's current `main` README describes a loop-free synthesizer using Z3, SyGuS input, length-bounded synthesis, and optional bit-vector downscaling. The pinned source files were reviewed at the exact commit above; do not silently substitute current `main` for the pin.

## Key methodological condition

The comparator must receive **only finite input/output demonstrations** that NRA also receives. It must not receive a hidden closed-form postcondition, a reference implementation, a benchmark label, or a task-specific invariant unavailable to NRA.

A viable encoding is to represent each demonstration as a separate constraint with a sample-specific precondition (input tuple equals the demonstrated input) and output equality. The collection of such constraints forms the training problem. The held-out input/output rows must not be supplied to synthesis; they are used only after synthesis for evaluation.

Do not encode the demonstrations as one unconstrained universal postcondition, and do not pass the closed-form target equation (e.g. `y == x + 1`) as the synthesis specification: either would change the information available to the baseline. The adapter must be tested against upstream `Constraint.verify` semantics and a deliberately conflicting/underspecified demonstration fixture before use.

## Narrow initial compatibility target

Use a small, independently generated pure-integer function family whose training interface is finite I/O pairs and whose tasks are representable by a common bounded loop-free grammar. Do not use PSB2 while its dataset rights remain unverified. Do not use GCD as the first target: the current GCD pilot is a bounded-loop synthesizer task and the integer Euclidean algorithm is not a natural fit for a loop-free grammar.

The first smoke test should use a simple task such as integer absolute value with:
- demonstrations containing positive, negative, and zero inputs;
- a held-out range with magnitudes not present in training;
- the same training pairs and held-out rows for NRA and `shack/synth`;
- explicit grammar, constant policy, maximum program length, timeout, and solver version;
- exact integer semantics and explicit handling of overflow (unbounded Z3 integers here);
- failed synthesis, timeout, invalid output, and exceptions counted as failures.

This smoke test only establishes adapter compatibility. It does not establish generalisation across 200 unseen tasks, and absolute value is not a substitute for a predeclared multi-family G2 suite.

## Fairness and cost accounting

Record separately:
1. environment creation / dependency installation;
2. parsing and constraint construction;
3. synthesis wall time and process CPU time;
4. peak resident memory (not just Python allocations);
5. solver statistics where available;
6. program verification time;
7. held-out evaluation time;
8. timeouts, unsolved tasks, invalid programs, and all failed tasks.

Use a clean isolated environment pinned to the upstream commit and exact Python/Z3 versions. Do not add Z3 or `shack/synth` to NRA's runtime dependencies. Use the upstream MIT code as an external comparator; do not copy or vendor it into this repository.

## Current decision

**Source-level compatibility: plausible, not yet demonstrated.** The adapter has not been implemented or executed against the pinned package in this repository. Before claiming integration, add a reproducible CI smoke test that installs the exact upstream commit, runs the demonstration-only absolute-value task, verifies it using the upstream checker, and tests held-out examples. If this cannot run reliably under the available Python/toolchain, stop and document the incompatibility rather than replacing the solver or weakening the comparison.

## Primary upstream sources

- Repository metadata and license: https://github.com/shack/synth
- Pinned README: https://github.com/shack/synth/blob/556b529433d0f4b73c9cd5c05671528fa48458ed/README.md
- Pinned specification API: https://github.com/shack/synth/blob/556b529433d0f4b73c9cd5c05671528fa48458ed/synth/spec.py
- Pinned integer operator library: https://github.com/shack/synth/blob/556b529433d0f4b73c9cd5c05671528fa48458ed/synth/oplib.py
- Pinned CEGIS implementation: https://github.com/shack/synth/blob/556b529433d0f4b73c9cd5c05671528fa48458ed/synth/synth_n.py
