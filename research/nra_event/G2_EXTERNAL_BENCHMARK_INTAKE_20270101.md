# G2 external benchmark intake: PSB2 — 2027-01-01

## Decision

PSB2 is a credible external program-synthesis benchmark source, but it is **not a drop-in set of 200 unseen task families**. It contains 25 problem families, each with edge cases and up to one million generated input/output examples. A benchmark protocol must distinguish unseen input/output examples from unseen synthesis tasks; the former cannot be relabeled as the latter.

## Source and format

The official PSB2 dataset record is Zenodo version 1.0.1, DOI 10.5281/zenodo.5084812. It describes 25 problems, with separate edge and random cases; random cases are generated from problem-specific distributions. Each case contains inputs and expected outputs. The official description recommends training on all edge cases plus a sampled random training set and evaluating on a larger unseen random test set.

The full archive is approximately 2.1 GB, so downloading the entire archive is not justified for the first pilot. Select a small, predeclared subset of problem families and stream/sample only required cases.

## Licensing boundary

The official Zenodo landing page exposes a rights/license section but the retrieved page did not clearly state a dataset license. The helper repository `thelmuth/psb2-python` is explicitly EPL-2.0; that license applies to the helper code, not automatically to the dataset. Do not import the helper package or redistribute dataset files until the relevant dataset terms are verified. Prefer a minimal CSV/JSONL reader for a local, user-controlled copy after confirming the data terms.

## Why PSB2 does not automatically satisfy G2

- It provides 25 benchmark problem definitions, not 200 independent problem families.
- Its million random cases per problem are input/output examples for a target problem; counting those as 200 unseen synthesis tasks would inflate the denominator.
- The current NRA synthesis engine uses a supplied nine-operator DSL. Many PSB2 problems require richer control flow, data types, strings, collections, output channels and problem-specific semantics. A benchmark adapter must not silently translate away these requirements.
- A fair baseline must solve the same task specification and use the same training examples, test examples, timeout, resource budget and output semantics.

## Recommended pilot

1. Start with 3–5 PSB2 problem families whose input/output types and semantics can be represented without weakening the task.
2. Use official edge cases in training as specified by the suite; sample random training examples from a fixed seed and reserve disjoint random cases for held-out evaluation.
3. Add schema checks for types, stdout versus return values, empty collections, boundary cases and deterministic serialization.
4. Run direct conventional synthesis and NRA side by side. If the current DSL cannot express a problem, mark it unsupported rather than filtering difficult cases or modifying expected outputs.
5. Report per-problem exactness, solved-task rate, held-out case accuracy, runtime, memory and abstention. Treat problem-family count and input/output case count as separate denominators.
6. Only after the pilot is stable should the team decide whether PSB2 is an appropriate G2 external suite or whether a second benchmark is needed to provide enough independent task families.

## Provenance

- Official PSB2 dataset: https://zenodo.org/records/5084812
- Official suite description: https://www.cs.hamilton.edu/~thelmuth/PSB2/PSB2.html
- Dataset paper: Helmuth and Kelly, GECCO 2021, DOI 10.1145/3449639.3459285.
- Python sampling helper: https://github.com/thelmuth/psb2-python (EPL-2.0 helper-code license; not a dataset license).

No benchmark result or G2 status upgrade is claimed by this intake note.
