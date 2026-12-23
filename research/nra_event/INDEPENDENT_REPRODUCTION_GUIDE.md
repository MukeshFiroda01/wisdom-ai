# NRA independent reproduction guide

This guide is for an external researcher reproducing the current NRA gate evidence. It is deliberately separate from the claims being tested: passing these commands or capturing an environment manifest is not itself an independent reproduction.

## Reproduction rules

1. Use the exact commit SHA listed for the benchmark being reproduced. Do not silently substitute `main`, a newer branch head, or a different benchmark revision.
2. Use the full default seed set and task count unless the workflow below explicitly shards the work. Do not select seeds based on outcomes.
3. Preserve raw JSON output, environment manifest, stdout/stderr, and the exact command line. Record any dependency or platform deviation.
4. Do not tune thresholds, acceptance floors, baseline settings, or scoring after seeing results.
5. Report both the metric estimate and its uncertainty interval. For paired comparisons, retain the pairing by seed.
6. The frozen gates remain: G1 ≥99% exact primitive correctness and ≤1% false discoveries; G2 ≥95% on 200 unseen tasks; G3 ≥90% on 200 unseen compositions at depths 2–5 (bounded nine-operator DSL only); G4 at least three independent domains; G5 ≥10% end-to-end cost reduction with 95% CI lower bound >5%; G6 retain ≥80% of clean-condition advantage under stress; G7 independent reproduction within ±20%, ideally by two independent groups.

## Environment capture

Use Python 3.11.18 where possible. Install the numerical dependencies and test runner:

```bash
python -m pip install numpy scipy pytest
python -m research.nra_event.capture_reproduction_environment --output artifacts/environment.json
python -m pytest -q tests/research/
```

The manifest records Python, OS, CPU model/count, NumPy, SciPy, and BLAS/LAPACK configuration. It does not capture all native allocations or every transitive package version; independently record `python -m pip freeze`, CPU/RAM, and OS details as well.

## Frozen benchmark revisions and commands

Clone the repository once, then fetch and check out each benchmark SHA separately. The gate work is intentionally split across branches; do not combine unreviewed branches into one untracked implementation.

```bash
git clone https://github.com/MukeshFiroda01/wisdom-ai.git
cd wisdom-ai
mkdir -p artifacts
```

### G1 — primitive discovery and null controls

Use branch `research/nra-g1-sharded-audits`, commit `74f76dd5626c105662023aa32091328e456cbc8e`.

The full alternative-null design is 30 seeds × 7 predeclared families × 20 tasks/family, train size 500, validation size 2,000, alpha 0.05. Run the full matrix, not a single shard:

```bash
git fetch origin research/nra-g1-sharded-audits
git checkout --detach b5539f3d52580f8951c7195f84d9b8e076d80307
python -m research.nra_event.benchmark_contextual_alternative_nulls \
  --tasks-per-family 20 \
  --seeds 20261231 20270101 20270102 20270103 20270104 20270105 20270106 20270107 20270108 20270109 20270110 20270111 20270112 20270113 20270114 20270115 20270116 20270117 20270118 20270119 20270120 20270121 20270122 20270123 20270124 20270125 20270126 20270127 20270128 20270129 \
  --train-size 500 --validation-size 2000 --alpha 0.05 \
  > artifacts/g1-alternative-null.json
```

The heavy-tail verifier is a separate analysis. Use the same 30 seed list and 20 tasks/family, with the same train/validation sizes and alpha:

```bash
python -m research.nra_event.benchmark_contextual_welch_heavy_tail \
  --tasks-per-family 20 \
  --seeds 20261231 20270101 20270102 20270103 20270104 20270105 20270106 20270107 20270108 20270109 20270110 20270111 20270112 20270113 20270114 20270115 20270116 20270117 20270118 20270119 20270120 20270121 20270122 20270123 20270124 20270125 20270126 20270127 20270128 20270129 \
  --train-size 500 --validation-size 2000 --alpha 0.05 \
  > artifacts/g1-heavy-tail.json
```

Also reproduce the strict primitive-discovery audit and report exact correctness, false discovery rate, and abstentions separately. Do not count a successful workflow or a shard artifact as a scientific pass until all required shards are validated and aggregated.

### G2 — cross-task utility and unseen-task generalization

Use branch `research/nra-g2-cross-task-utility-audit`, commit `97f300b07296ec588b076a816c22f82ab8bbafd3`. The default seed set and confirmatory protocol are defined in the benchmark:

```bash
git fetch origin research/nra-g2-cross-task-utility-audit
git checkout --detach 97f300b07296ec588b076a816c22f82ab8bbafd3
python -m research.nra_event.benchmark_g2_cross_task_utility_generalization \
  --output artifacts/g2-cross-task-utility.json
```

Retain the paired baseline-vs-selector results, held-out task results, discovery/setup time, and full end-to-end cost. The selector's setup cost must not be excluded.

### G4 — equal-supervision finite-state composition control

Use branch `research/nra-g4-equal-supervision-control`, current paired-comparison follow-up commit `2e1b0a532cfb4080ce8440354655efcfae53fa5f` (or a later commit only if the independent report explicitly records it):

```bash
git fetch origin research/nra-g4-equal-supervision-control
git checkout --detach 2e1b0a532cfb4080ce8440354655efcfae53fa5f
python -m research.nra_event.benchmark_g4_equal_supervision_control \
  --output artifacts/g4-equal-supervision.json
```

The direct learner receives both intermediate and final labels encoded jointly; the component route learns the two binary components. Report sequence-level and composed-task exactness, paired per-seed differences, setup time, and the synthetic-domain limitation. One FSM domain is not sufficient for G4's three-independent-domain requirement.

### G5 — active-query end-to-end cost

Use branch `research/nra-g5-oracle-cost-sensitivity`, commit `08c473600882b84d9750e8ef418e2c9daca367ba`:

```bash
git fetch origin research/nra-g5-oracle-cost-sensitivity
git checkout --detach 08c473600882b84d9750e8ef418e2c9daca367ba
python -m research.nra_event.benchmark_g5_oracle_cost_sensitivity \
  --tasks 100 --output artifacts/g5-oracle-cost.json
```

Reproduce the separate 30-seed version-space memory profile. Report oracle-query count, learner/program evaluation time, setup time, end-to-end wall time, CPU, and memory scope. Python `tracemalloc` is not equivalent to process RSS and excludes native allocations.

### G6 — noise robustness and repetition/diversity

First reproduce the frozen random-episode primary audit using branch `research/nra-g6-repeated-trace-denoising`, commit `3896789ab799b039035d57647d9dadc6fb29e6a9`:\n\n```bash\ngit fetch origin research/nra-g6-repeated-trace-denoising\ngit checkout --detach 3896789ab799b039035d57647d9dadc6fb29e6a9\npython -m research.nra_event.benchmark_g6_repeated_trace_denoising --tasks 20 --output artifacts/g6-primary.json\n```\n\nThen reproduce the exploratory fixed-budget sweep using branch `research/nra-g6-repetition-diversity-sweep`, commit `b8e88ac0a722f69f1c9e4963e6392bc2cd739b0d`:

```bash
git fetch origin research/nra-g6-repetition-diversity-sweep
git checkout --detach b8e88ac0a722f69f1c9e4963e6392bc2cd739b0d
python -m research.nra_event.benchmark_g6_repetition_diversity_sweep \
  --tasks 20 --output artifacts/g6-repetition-diversity.json
```

**Important:** the sweep commit SHA above must be verified against GitHub before execution; use the exact current branch head if it differs and record that SHA. Keep raw observation budget (16 episodes/128 symbols), unique input-sequence diversity, and compressed learner-input count distinct in all reports. Do not replace the frozen primary G6 result with the exploratory sweep.

## Independent report template

Each independent group should publish:

- Organization/team and researcher names (or a stable anonymized identifier).
- Date, hardware, OS, Python, NumPy/SciPy/BLAS, dependency lock, and source commit SHA.
- Exact commands, all seeds, all task counts, and any deviations.
- Raw machine-readable results and checksums.
- Metric-by-metric original vs reproduced estimate, absolute difference, relative difference, and uncertainty interval.
- Failures, missing tasks, exclusions, and any non-determinism.
- Explicit statement whether the reproduction was run independently from the original authors' environment and whether any implementation was modified.

A G7 pass requires independent reproduction of the predeclared results within ±20% under the frozen comparison protocol; preferably two independent groups. A self-run CI job, environment manifest, or rerun by the same author is useful reproducibility evidence but is not independent reproduction.

## Current interpretation

The present repository evidence is mixed: G3 passes only inside the bounded DSL; G4 has promising equal-supervision evidence in one synthetic FSM domain; G2, G5 and G6 remain below their frozen floors; G1's full stress audit and aggregation remain under execution; and no external independent group has yet reproduced the results. This guide is a handoff aid, not a claim that G7 has passed.
