# G7 external reproduction package: G6 robustness negative result

## Purpose and evidence boundary

This package enables an independent group to reproduce the **negative G6 robustness result** from the frozen synthetic binary Mealy composition experiment. It does not claim that G6 passed. The original experiment failed the frozen robustness-retention requirement at all three declared noise levels.

The independent group must run from its own clean clone and environment. An author-run CI rerun is not independent evidence.

## Frozen source and reference

- Repository: https://github.com/MukeshFiroda01/wisdom-ai
- Frozen source commit: `167f6f85f243f96105a4031a4c91e4b957ffdf14`
- Benchmark: `research/nra_event/benchmark_g6_compositional_noise.py`
- Generator/learner source dependencies at the same commit:
  - `research/nra_event/stateful_primitives.py`
  - `research/nra_event/stateful_edsm.py`
  - `research/nra_event/stateful_suffix_noise_tolerant.py`
- Original GitHub Actions run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52754011349
- Original raw artifact name: `nra-g6-compositional-noise`
- Original artifact ID: `18278225257`
- Raw JSON file: `g6-compositional-noise.json`
- Raw JSON SHA-256: `098a4f446220dfc5ed8bda184ca1789e45180b21538b11f9a3b73133ab6209a3`
- Reference artifact SHA-256 (Actions ZIP): `d169c81934d133af7766fc2cf8aca72c3c4a5d4cf5f190165724ac0f0e1795e2`

The artifact contains 30 seed clusters, 16 composed tasks per seed, three stress levels (1%, 5%, 10%), 100 held-out sequences per composed task, and explicit split audits. All 480 per-seed/task split-audit rows report zero train/test sequence overlap.

## Reproduction environment recorded by the author run

- Python: CPython 3.11.18
- NumPy: 2.4.6
- Runner OS: Ubuntu 26.04.1 LTS
- The original workflow installed NumPy without a version pin; the observed resolved version above is recorded from the job log. This is not a fully frozen OCI image and must be reported as an environment limitation.

## Clean-clone command

```bash
git clone https://github.com/MukeshFiroda01/wisdom-ai.git
cd wisdom-ai
git checkout 167f6f85f243f96105a4031a4c91e4b957ffdf14
python -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.4.6
mkdir -p artifacts
python -m research.nra_event.benchmark_g6_compositional_noise \
  --seeds 20261201 20261202 20261203 20261204 20261205 20261206 20261207 20261208 20261209 20261210 \
          20261211 20261212 20261213 20261214 20261215 20261216 20261217 20261218 20261219 20261220 \
          20261221 20261222 20261223 20261224 20261225 20261226 20261227 20261228 20261229 20261230 \
  --output artifacts/g6-compositional-noise.external.json
sha256sum artifacts/g6-compositional-noise.external.json
git rev-parse HEAD
python --version
python -c "import numpy; print(numpy.__version__)"
```

Do not edit source, generator, split logic, seeds, learner settings, noise levels, or metric definitions. Preserve stdout, stderr, exit code, raw JSON, and all environment metadata. If the command fails, submit the failure without silently patching the frozen run.

## Primary comparison

Compare the following fields in the reference and reproduction JSON:

- `summaries.0.01.retention_95_ci`
- `summaries.0.05.retention_95_ci`
- `summaries.0.1.retention_95_ci`
- `bit_budget_matched_direct_final_only_summaries.0.01.retention_95_ci`
- `bit_budget_matched_direct_final_only_summaries.0.05.retention_95_ci`
- `bit_budget_matched_direct_final_only_summaries.0.1.retention_95_ci`
- `gate_acceptance.overall_threshold_pass`

The original bit-budget-matched comparator did not pass at any stress level. Its retention point estimates were -0.1707, 0.0098 and 0.0000; its 95% seed-cluster intervals were [-0.3696, 0.0042], [0.0000, 0.0255] and [0.0000, 0.0000]. The information-richer direct comparator also failed at every level. These are reference values, not acceptance thresholds.

The experiment's primary methodological caveat is preserved: the direct two-output comparator receives twice the aggregate supervised output-bit budget of the component learners. The artifact also includes a final-output-only direct control with matched aggregate output-bit budget. Report both; do not silently choose the more favorable comparator.

## What an independent submission must include

1. Organization and public contact, plus an independence declaration.
2. Frozen commit, Python/NumPy versions, OS, CPU model/count, and exact command.
3. Raw JSON, SHA-256, stdout/stderr and exit status.
4. Recomputed six retention intervals and gate decision.
5. Split-overlap audit and any deviations.

A project reviewer must authenticate independence and inspect the raw outputs. A second author-run CI job is not an external reproduction. Because the primary retention estimands can be negative or near zero, a relative ±20% error ratio is not automatically meaningful for this artifact. Before seeing an external result, the evaluator must preregister an appropriate absolute or normalized tolerance for the signed retention estimands, preserve the original seed-cluster uncertainty calculation, and compare all six intervals and the gate decision. This tolerance definition is an outstanding G7 protocol item, not a change to the G6 80% robustness floor. G7 remains open until an unaffiliated group completes and a reviewer verifies the rerun.
