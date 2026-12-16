# Program induction — first controlled prototype

## Question

Can a small system infer a reusable procedure from input/output examples and execute it on unseen inputs, without training a large neural sequence model?

## Method

The prototype in `program_induction.py` searches a transparent domain-specific language of nine deterministic list operators. It enumerates compositions breadth-first, so the first matching program is shortest by operator count. It is evaluated on procedurally generated hidden programs, with six training examples and twenty held-out inputs per task.

The benchmark reports synthesis coverage, held-out generalization, search nodes, and wall time. A lookup-table memorizer is not a meaningful competitor on unseen inputs; a proper next comparison must include a small learned program predictor and a grammar-guided/neural synthesizer under matched data and compute.

## Important limitations

- The primitive vocabulary is hand-designed and known to the synthesizer.
- Tasks are narrow list transformations, not natural language, perception, or open-world reasoning.
- Finite examples can admit multiple programs; a shortest matching program can be spurious.
- Search cost grows exponentially with grammar size and depth.
- This is a test of compositional algorithm discovery, not general intelligence.

## Interpretation rule

A synthesized program counts as generalized only if it matches all held-out inputs. Synthesis success alone is insufficient. Report results across multiple seeds and vary the number of examples, grammar size, and maximum depth before claiming a useful capability.
