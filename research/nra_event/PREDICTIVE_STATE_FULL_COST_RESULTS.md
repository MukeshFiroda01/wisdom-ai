# Predictive-state full-cost benchmark results

**Status:** completed ten-seed controlled component benchmark rerun on the current research revision; not an NRA acceptance-gate pass.  
**Workflow:** [run 50384947288](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50384947288)  
**Artifact:** `nra-predictive-state-full-costs`, ID `17265297960`  
**Code revision:** `0d9e1e3ad040e167318246befa4ebeab2ae3628f`

## Protocol

- 10 independent task seeds.
- 8 state dimensions; 160 training transitions; 120 test transitions.
- Same fitted diagonal affine transition and same exact target trajectory for all methods.
- Methods: full-prefix replay, one-pass incremental update, prefix memoization.
- Each seed/method ran in a fresh subprocess; method order rotated across seeds.
- Five uninstrumented inference timing repetitions per seed/method; median used per seed.
- Fit time measured separately.
- Process peak RSS and Python allocation peak measured separately from timed inference.
- All three methods required to match the exact same target trajectory.

## Results

Values below are means across ten seed-level observations, with 95% Student-t confidence intervals where shown.

| Metric | Full replay | Incremental | Memoized |
|---|---:|---:|---:|
| Fit wall time | 0.5045 ms [0.4832, 0.5258] | 0.5086 ms [0.4933, 0.5238] | 0.5001 ms [0.4884, 0.5118] |
| Inference wall time | 14.2308 ms [13.8403, 14.6212] | 0.3912 ms [0.3829, 0.3996] | 0.4551 ms [0.4428, 0.4674] |
| Transition evaluations | 7,260 | 120 | 120 |
| Peak Python allocation | 8,736 bytes | 8,632 bytes | 50,824 bytes |
| Returned trajectory storage | 7,680 bytes | 7,680 bytes | 7,680 bytes |
| RMSE | approximately 2e-15 | approximately 2e-15 | approximately 2e-15 |

Process peak RSS includes the interpreter and imported dependencies. Means were approximately 48.02 MB for replay, 48.04 MB for incremental, and 48.16 MB for memoization. This is a small absolute difference on this runner; do not generalize it as a stable memory ratio.

### Paired wall-time comparisons

- Incremental vs replay: **97.25% lower inference wall time**, 95% CI **97.17% to 97.33%**.
- Memoized vs replay: **96.80% lower inference wall time**, 95% CI **96.75% to 96.85%**.
- Memoized vs incremental: memoization was **0.0639 ms slower** per test sequence (0.4551 vs 0.3912 ms; approximately 16.3% slower relative to incremental).

The large replay comparison is expected because replay deliberately recomputes every prefix and performs 7,260 transitions, while the ordinary incremental algorithm performs 120. **Incremental update is the appropriate strong conventional baseline.** The result supports ordinary incremental state maintenance, not a new NRA advantage.

Memoization performs the same 120 transition evaluations as incremental update, but is slower and has about 5.9× the peak Python allocation in this test. The implementation constructs a prefix cache and then returns a stacked trajectory; the cache itself is not retained by the returned object. Therefore, returned trajectory storage is the same 7,680 bytes for all methods. Temporary cache overhead is reflected in peak allocation/RSS, not persistent cache storage.

## Reuse-cost estimates

The script estimates fit-time amortization as measured fit time divided by reuse count, plus measured inference time. It assumes the same fitted transition is reused; it does not time separate batches of 1/10/100/1,000 workloads.

| Reuses | Replay | Incremental | Memoized |
|---:|---:|---:|---:|
| 1 | 14.735 ms | 0.900 ms | 0.955 ms |
| 10 | 14.281 ms | 0.442 ms | 0.505 ms |
| 100 | 14.236 ms | 0.396 ms | 0.460 ms |
| 1,000 | 14.231 ms | 0.392 ms | 0.456 ms |

These are arithmetic amortization estimates, not independent measured reuse experiments.

## Interpretation and limitations

1. All methods preserve the same predictions to floating-point precision. There is no accuracy sacrifice in this particular stable, known-transition task.
2. Full replay is an intentionally quadratic reference. Its 97.9% disadvantage does not establish novelty or superiority over conventional methods.
3. Incremental update is faster than memoization and has lower peak Python allocation. No evidence supports promoting prefix memoization as the preferred update mechanism here.
4. This is synthetic diagonal affine dynamics with a transition held stable during the test interval. It does not test nonlinear, coupled, stochastic, partially observed, or changing mechanisms.
5. Peak RSS includes interpreter/import baseline; Python allocation is measured separately; energy is not measured.
6. CPU process-time samples are retained in the raw artifact, but process CPU time can exceed wall time when native threads run concurrently. Wall-time conclusions are based on paired monotonic-clock measurements.
7. The study does not establish G5: it omits real workload transfer, energy, deployment, maintenance, and broader full-system cost.

**Decision:** keep incremental update as the conventional baseline. Treat memoization as a memory/time trade-off, not an improvement. The next useful experiment must compare incremental updates against a genuinely different candidate on nonlinear/coupled held-out systems, including model-change adaptation and full cost accounting.
