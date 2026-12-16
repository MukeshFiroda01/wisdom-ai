# Predictive state updates: first controlled comparison

## Question

Can a learned state predictor avoid repeated recomputation while retaining useful
accuracy when the underlying transition changes?

## Methods

For diagonal affine dynamics, each coordinate follows
\[
x_{t+1}=a\odot x_t+b\odot u_t+c.
\]

The experiment compares:

1. **Full prefix replay:** recompute every prefix from the initial state. This
   deliberately models a system that forgets its previous internal state.
2. **Learned incremental update:** fit the transition on an initial stable
   segment, then apply one learned transition per new event.
3. **Prefix memoization:** retain every computed prefix state. Appending still
   requires one transition, so it has the same arithmetic as incremental
   updating but O(Td) retained state.
4. **Predictive update with correction:** apply the learned transition and
   compare the predicted state with a noisy observation. Reset to the
   observation only when residual norm exceeds a threshold. Observation checks
   are charged at every step.
5. **Post-change oracle:** an explicitly privileged lower-bound reference that
   knows the changed transition. It is not a learned competitor.

## Accounting

- Count transition evaluations separately from wall-clock time.
- Report retained state count/bytes for prefix memoization.
- Count every observation check and every correction.
- Report held-out RMSE against the underlying noiseless state.
- Keep model fitting separate from inference; the benchmark reports its training
  sample count and does not pretend fitting is free.

For T test events, full prefix replay performs T(T+1)/2 transition evaluations;
incremental, memoized append, and predictive paths each perform T. This is an
algorithmic count, not a claim about real hardware FLOPs or energy.

## Falsifiable expectations

- Replay should be quadratic and agree numerically with the learned incremental
  path when both use the same fixed transition.
- Prefix memoization should not beat incremental append computation; it buys
  historical prefix lookup at a memory cost.
- A stale learned predictor should drift after the transition shift.
- Observation-triggered correction may reduce error, but it must pay for every
  observation check and can still be worse than a correctly updated exact
  incremental model.

## Scope and limitations

This is a small synthetic diagonal state-space benchmark, not evidence of
general intelligence, a new learning law, or transformer replacement. A
positive result would justify testing nonlinear, coupled, stochastic, and
partially observed systems. A negative result would still narrow the search:
ordinary incremental state maintenance may explain the apparent gain without
requiring a new NRA primitive.


## Sparse observation scheduling experiment

- Added a separate baseline that predicts every event but reads/corrects against observations only at fixed intervals (1, 5, 10, 25, 50 steps).
- The benchmark sweeps correction thresholds and reports prediction RMSE, transition evaluations, observation checks, correction count and retained state count.
- Scheduled checks occur at indices k-1, 2k-1, etc.; a trailing partial interval is not force-checked. This makes observation-read counts explicit.
- The benchmark does not measure physical sensor activation, communication energy, or wall-clock savings. It is a synthetic diagonal affine process, so no architecture-level novelty or energy claim follows.
- CI is pending.
