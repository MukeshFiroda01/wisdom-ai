# G7 independent reproducer quickstart

## The smallest useful independent task

Reproduce the finite-domain semantic-alias audit in PR #93 from a clean clone. This is a deliberately bounded, deterministic benchmark: it is suitable for an independent implementation/environment check without paid services or private data. It is **not** a reproduction of every NRA gate, a proof of global program equivalence, or evidence that G7 has passed.

- Repository: `https://github.com/MukeshFiroda01/wisdom-ai`
- Frozen source commit: `c46c034d48e1de23024a8472c8964c7376ed989e`
- Source PR: [#93 — G3 exhaustive finite-domain semantic alias audit](https://github.com/MukeshFiroda01/wisdom-ai/pull/93)
- Benchmark: `research/nra_event/benchmark_g3_exhaustive_semantic_classes.py`
- Primary metric: `alias_excess_program_count`
- Required secondary checks: `programs_examined`, `distinct_finite_domain_signatures`, `nontrivial_equivalence_class_count`, `largest_equivalence_class_size`, and all five `known_identity_checks`.

The frozen protocol enumerates every program of depth 0–5 over the nine supplied operators (66,430 programs) and evaluates each over all 156 input tuples of lengths 0–3 over {-2,-1,0,1,2}. Two programs are grouped only when their complete output tuples match over every declared input. This is finite-domain observational equivalence only.

## Clean-clone commands

Requirements: Git, Python 3.11+, and pytest for the regression test. The benchmark itself uses the Python standard library plus repository code; no API key, GPU, external dataset, or paid service is required.

```bash
git clone https://github.com/MukeshFiroda01/wisdom-ai.git
cd wisdom-ai
git fetch origin refs/pull/93/head:refs/remotes/origin/pr-93
git checkout c46c034d48e1de23024a8472c8964c7376ed989e
python -m pip install pytest
python -m pytest -q tests/research/test_nra_event_g3_exhaustive_semantic_classes.py
mkdir -p artifacts
python -m research.nra_event.benchmark_g3_exhaustive_semantic_classes \
  --max-depth 5 --max-input-length 3 \
  --output artifacts/g3-finite-domain-semantic-classes.external.json
python -c "import hashlib,pathlib; p=pathlib.Path('artifacts/g3-finite-domain-semantic-classes.external.json'); print(hashlib.sha256(p.read_bytes()).hexdigest())"
git rev-parse HEAD
python --version
```

The final `git rev-parse HEAD` must equal the frozen source commit above. Do not edit the benchmark, operators, inputs, or parameters. If any command fails, preserve the complete error and do not patch the run silently.

## What to submit

Attach the unmodified JSON output and provide:

1. Group name/organization and a public institutional or project contact.
2. A declaration of whether anyone in the group has an author affiliation, received author assistance, or modified the protocol.
3. Exact `git rev-parse HEAD`, Python version, OS, CPU model/count, and command exit status.
4. SHA-256 of the raw JSON output.
5. The value of `alias_excess_program_count` and all required secondary checks.
6. Full stdout/stderr and any deviations.

A numerical comparison is made against the author's artifact from the same frozen commit, using the same primary metric and the existing maximum ±20% tolerance. The author reference artifact must be available before the result is adjudicated; do not guess or reconstruct its value from this document.

## Independence and decision rule

The submitting group must execute from its own clean clone and account/environment. A second author-run CI job, another machine controlled by the authors, or a self-attestation without reviewer verification is not independent evidence. Reviewers must authenticate affiliation, inspect the clean-clone provenance and raw output, and verify the metric comparison.

A matching finite-domain audit only reproduces this narrow benchmark. It does not validate open-ended semantic equivalence, general intelligence, or the other six gates. G7 remains open until the independent execution and evidence are reviewed.
