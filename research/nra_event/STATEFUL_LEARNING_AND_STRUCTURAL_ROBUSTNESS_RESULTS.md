# Stateful Learning and Structural Robustness Results

**Status:** completed synthetic benchmark suite; evidence is exploratory and limited to deterministic finite-state transducers.  
**Benchmark workflow:** [run 50251512078](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50251512078)  
**Benchmark code revision:** `515e23f93c11335ef4e9e0fcbe06f9b886d60667`  
**Artifacts:** `stateful-complexity-sweep` (ID 17208348649), `stateful-sweep-smoke` (ID 17208238421), `stateful-structural-robustness` (ID 17208393723).  
**Scope:** synthetic deterministic Mealy machines. These are not language-model, general intelligence, real-world robotics, or production workload evaluations.

## 1. Stateful complexity sweep

The full sweep used three independent seeds (20261217, 20261218, 20261219), 20 generated tasks per family per seed, random Mealy nominal-state tiers 4, 6, and 8, training budgets 4, 8, 16, 32, and 64, training episodes of length 8, and 100 held-out sequences per task. The learners were a prefix-tree memorizer, a state-merging baseline, and an EDSM-style Mealy learner. All learners were evaluated on paired training/held-out sequences; generator labels were used for scoring only, not as learner inputs. Aggregates are medians across per-seed task medians, with MAD retained in the artifact.

### Main results

- **Small structured modular family:** at nominal tier 4, both EDSM and state-merging reached 100% median exact-machine recovery from budget 8 onward. At budget 4, EDSM exact recovery was 75% versus 35% for state-merging. EDSM's build time was higher (about 0.43 ms vs 0.21 ms at budget 8; about 1.43 ms vs 0.77 ms at budget 64). Both produced compact models (about 78 serialized bytes at tier 4).
- **Random Mealy tier 4:** both EDSM and state-merging reached 100% exact recovery from budget 8 onward. At budget 4, EDSM was 68% versus 45.5% for state-merging. EDSM remained slower to build (about 0.35 ms vs 0.22 ms at budget 8; 1.15 ms vs 0.82 ms at budget 64).
- **Random Mealy tier 6:** EDSM median exact recovery was 46% at budget 4, 79% at budget 8, and 100% at budget 16. State-merging was 28%, 68%, and 97%, respectively. At budget 16, EDSM build time was about 0.72 ms versus 0.52 ms; at budget 64, about 1.61 ms versus 1.10 ms.
- **Random Mealy tier 8:** EDSM median exact recovery was 30.5% at budget 4, 59.5% at budget 8, 93.5% at budget 16, and 100% at budgets 32 and 64. State-merging was 21%, 52.5%, 80.5%, 99%, and 100%. At budget 32, EDSM build time was about 2.12 ms versus 1.02 ms for state-merging; at budget 64, 3.26 ms versus 1.46 ms. EDSM's model at budget 32 was slightly smaller (median 133 vs 144 bytes), but this did not offset the build-time disadvantage.
- **Prefix-tree memorization:** it had very low exact-machine recovery and low event coverage across the sweep. This is an expected weakness of memorizing finite observed prefixes rather than inferring reusable state transitions; it is a useful lower baseline, not the strongest comparator.

### Interpretation

The sweep supports a bounded claim: state-merging and EDSM-style automata inference can recover compact deterministic state machines from short episodes, with more data needed as machine complexity increases. It does **not** show EDSM is computationally superior to state-merging. Across many matched settings EDSM achieves somewhat higher recovery at intermediate budgets but incurs materially higher construction cost. At high budgets the accuracy gap often closes while the build-time gap remains.

The median exact-recovery figures are task-level medians aggregated by seed; they are not pooled per-sequence accuracy and should not be presented as a universal success rate. See the raw artifact for per-seed values, MAD, event accuracy, coverage, state counts, serialized size, and timings.

## 2. Structural robustness sweep

The structural sweep used three seeds (20261225, 20261226, 20261227), 8 tasks per configuration per seed, nominal state sizes 4 and 8, input alphabet sizes 2/3/4, output alphabet sizes 2/4, training budgets 4/16/32, training episodes of length 8, and 100 held-out sequences per task. Learners were evaluated on identical training and held-out sequences. Aggregation is median and MAD across per-seed task medians.

### Observed pattern

- EDSM and state-merging generally perform best when input/output alphabets are small and the state space is modest.
- Increasing alphabet size makes the inference problem substantially harder, even with the same nominal state tier and training budget.
- For nominal 8-state machines with input alphabet 2 and output alphabet 4, EDSM exact recovery rises from 28% at budget 4 to 100% at budget 16; event coverage rises from 68.3% to 100%.
- For nominal 8-state machines with input alphabet 3 and output alphabet 4, EDSM exact recovery is 2.5% at budget 4, 57.5% at budget 16, and 88.5% at budget 32. Corresponding event coverage is 36.7%, 77.4%, and 95.6%. At budget 32 median build time is about 9.59 ms.
- For nominal 8-state machines with input alphabet 4 and output alphabet 4, EDSM exact recovery is 0% at budget 4, 24% at budget 16, and 76.5% at budget 32. Event coverage is 27.1%, 59.6%, and 91.0%. Median build time reaches about 17.54 ms at budget 32.
- At the hardest tested configuration (input alphabet 4, output alphabet 4, nominal 8 states, budget 32), state-merging's median exact recovery is about 20.5%, versus 76.5% for EDSM; however, EDSM's median build time is about 17.54 ms versus 8.42 ms. EDSM is more accurate here, but not cheaper.

This is a real scaling warning: more input/output symbols increase the number of transition distinctions the learner must identify. A claim that the approach is broadly sample-efficient must be tested across larger state counts, alphabets, longer horizons, noisy observations, and unseen generator families.

## 3. What this evidence establishes—and what it does not

**Supported:**
- On these synthetic deterministic machines, state-based inference can generalize beyond observed episodes and produce far smaller representations than a raw prefix tree.
- EDSM-style inference can outperform the tested state-merging baseline on some harder finite-sample configurations, especially the largest-alphabet structural condition.
- Training budget, state count, and alphabet size materially affect recovery, coverage, model size, and construction time.

**Not established:**
- No evidence here that NRA as a complete architecture outperforms transformers, conventional sequence models, recurrent networks, databases, or production state machines.
- No evidence of lower end-to-end energy, memory, latency, or total cost after accounting for discovery and model construction.
- No real-world domain validation, noisy/non-deterministic system validation, adversarial robustness, or independent external reproduction.
- No claim that the learner is novel: EDSM and state-merging are established automata-learning ideas used here as candidate mechanisms/baselines.

## 4. Required next experiments

1. **Incomplete-episode robustness:** the branch has since added a controlled truncation benchmark (commit `0f0689509b774dbac69016eb78a51ad03da7024f`). Measure exact recovery and coverage against maximum observed prefix lengths 2/4/6/8, keeping test sequences and tasks paired.
2. **Noisy and nondeterministic transitions:** test stochastic output and observation corruption; deterministic Mealy results cannot support claims about real environments.
3. **Larger complexity grid:** extend state tiers and alphabet sizes, record failures and runtime scaling, and include memory/serialized representation costs.
4. **Fair end-to-end cost:** include data acquisition, discovery, model construction, prediction, update/retraining, and amortization at reuse counts 1/10/100/1,000.
5. **Independent replication:** freeze hypotheses, thresholds, code, seeds, and baselines before a separate implementation or research group attempts reproduction.

## 5. Reproducibility notes

The benchmark artifact records configuration, per-run summaries, per-seed aggregate values, and scope. The smoke artifact is a pipeline check only and is not a substitute for the full sweep. Timings are environment-specific CI measurements and should be treated as comparative within-run observations, not portable absolute latency claims.

The full research workflow completed successfully with no failed steps. This indicates the scripted experiments and artifact uploads completed; it does not mean the scientific hypotheses passed every threshold.


## 6. December 18 follow-up evidence

A later expanded run on revision `2be0a4baaca70a57d1db9b04f2accb0ccb191dab` completed the expanded complexity, structural robustness, incomplete-episode, contextual validation, behavior-first, symbolic/hybrid, composition, and predictive-update benchmarks. The audited results and updated artifact provenance are documented in [December 18 Research Evidence Audit](DECEMBER_18_RESEARCH_EVIDENCE_AUDIT.md).

The newer results refine the earlier figures in this report. In particular, state-merging matches EDSM at 100% median exact recovery for the random 8-state tier at budget 64 while building faster (1.297 ms vs 2.862 ms). Contextual mean discovery also fails an important variance-only negative control: clean-test MAE is worse than the global model on all three seeds, despite positive validation gains. See the follow-up audit before reusing earlier figures as the latest result.
