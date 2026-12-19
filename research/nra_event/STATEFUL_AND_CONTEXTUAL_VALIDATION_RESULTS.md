# Stateful and contextual validation results

**Run:** [NRA research workflow 50251512078](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50251512078)  
**Code under test:** `515e23f93c11335ef4e9e0fcbe06f9b886d60667`  
**Status:** all 50 benchmark stages and cleanup steps completed successfully. The standard test workflow also passed separately.

These are synthetic finite-state and sparse-affine experiments. They do not establish general intelligence, real-world transfer, or superiority over transformer models.

## 1. Stateful learning: the strongest positive result

The full stateful sweep used three seeds (20261217–20261219), 20 tasks per family per seed, budgets 4/8/16/32/64, 100 held-out sequences per task, and separate deterministic streams for machine generation and input episodes. Results aggregate task medians within each seed, then report the median and MAD across the three seed-level values.

For random Mealy machines, at a training budget of 64:

| Nominal states | Learner | Exact machine rate | Event coverage | Serialized bytes | Build ms | Predict ms |
|---:|---|---:|---:|---:|---:|---:|
| 4 | EDSM-Mealy | 1.00 | 1.00 | 78 | 1.152 | 0.176 |
| 4 | Prefix tree | 0.23 | 0.23 | 2,864.5 | 0.075 | 0.098 |
| 4 | State merging | 1.00 | 1.00 | 78 | 0.819 | 0.177 |
| 6 | EDSM-Mealy | 1.00 | 1.00 | 100 | 1.611 | 0.177 |
| 6 | Prefix tree | 0.23 | 0.23 | 2,864.5 | 0.075 | 0.100 |
| 6 | State merging | 1.00 | 1.00 | 100 | 1.099 | 0.179 |
| 8 | EDSM-Mealy | 1.00 | 1.00 | 144 | 3.262 | 0.178 |
| 8 | Prefix tree | 0.23 | 0.23 | 2,864.5 | 0.076 | 0.100 |
| 8 | State merging | 1.00 | 1.00 | 144 | 1.455 | 0.179 |

At a lower budget of 8 on modular systems with nominal tier 4, both EDSM-Mealy and state merging reached 1.00 median exact rate and coverage, while prefix trees reached 0.03 coverage/exact rate and used 626 serialized bytes versus 78. These results support state merging as a compact, reusable representation on these generated families. They do **not** show an NRA-specific advantage: EDSM-Mealy and state merging are conventional automata-learning baselines, and their build time is higher than prefix-tree construction.

## 2. Structural robustness: alphabet size and complexity matter

The structural sweep used three seeds (20261225–20261227), 8 tasks per configuration per seed, nominal state sizes 4/8, input alphabets 2/3/4, output alphabets 2/4, and budgets 4/16/32. Training and held-out sequences were paired across learners; metrics are medians across per-seed task medians.

Selected configurations:

| Input/output alphabet | Nominal states | Budget | Learner | Exact rate | Coverage | Bytes | Build ms |
|---|---:|---:|---|---:|---:|---:|---:|
| 2 / 2 | 4 | 16 | EDSM-Mealy | 1.00 | 1.00 | 78 | 0.538 |
| 2 / 2 | 4 | 16 | State merging | 1.00 | 1.00 | 78 | 0.321 |
| 4 / 4 | 8 | 32 | EDSM-Mealy | 0.765 | 0.910 | 401 | 17.542 |
| 4 / 4 | 8 | 32 | State merging | 0.205 | 0.673 | 668 | 8.417 |
| 2 / 4 | 8 | 16 | EDSM-Mealy | 1.00 | 1.00 | 155 | 1.537 |
| 2 / 4 | 8 | 16 | State merging | 0.930 | 0.983 | 155 | 0.753 |

The 4-input/4-output, 8-state configuration is a meaningful failure case: even at budget 32, exact recovery remains incomplete. More expressive alphabets increase the identification burden. It would be misleading to quote only the easy 2/2 configuration.

## 3. Contextual mean discovery: validation prevents some, not all, false positives

The contextual validation sample-size stress test used 25 tasks per family. In the variance-only family (no true hard mean switch), with 250 validation examples, 23 candidates were proposed and 10 were accepted (43.5%); the mean paired absolute-error gain was only 0.00299 and the mean lower 95% bound was slightly negative (-0.00020). This is a warning that the validation gate can still accept spurious contextual means on small validation samples.

A separate 50-task validation experiment found:
- True-switch family: 42 candidates proposed, all 42 accepted, 8 discovery abstentions; mean candidate test absolute error 0.00806 versus 1.34628 for the global model. This is a highly favorable synthetic case.
- Variance-only family: 45 proposed, 19 accepted, 26 rejected, 5 discovery abstentions. Candidate test absolute error among accepted cases averaged 0.02779 versus 0.02622 for the global model. Acceptance did not translate into a test improvement.

The variance-aware comparison is the more important corrective baseline. On 30-task runs, variance-only modeling improved validation log score over the global model on all 30 variance-only tasks (mean task gain 0.7727; bootstrap 95% CI 0.7332–0.8076). Adding contextual mean structure on top of the variance-aware model was evaluated on 29 tasks, winning on 28, with mean gain 0.0730. This small gain is not enough to justify a broad claim, especially given the candidate abstention and family-specific behavior. In gradual-transition tasks, contextual mean discovery abstained on 19/30 tasks, indicating that a hard-gate sparse-affine model is not a general solution to smooth regime changes.

A 12-task-per-family, three-seed comparison again showed substantial abstention for gradual transitions (6/12) and weaker contextual coverage than variance-aware alternatives. Small task counts mean these seed checks are diagnostics, not precise population estimates.

## 4. Additional bounded finite-state result

The workflow's modular affine transformation experiment recovered both generators on 100/100 tasks over modulus 31, with 3,600/3,600 held-out state-and-word tests exact and all 100 random-permutation controls rejected at fit. However, the affine hypothesis family and modulus were supplied; this is a bounded identification result, not open-ended discovery.

A separate identity-discovery benchmark on 30 tasks over a known 17-state domain and words up to length 5 used a generator table requiring 34 mean oracle queries versus 1,071 exhaustive word-state evaluations (96.8% fewer). It exactly agreed on the tested partitions for cyclic, dihedral, and non-invertible transformations. This assumes the complete finite domain and generator alphabet are known and trades oracle queries for stored tables.

## 5. What this establishes—and what it does not

**Supported:** compact state merging can recover the generated finite-state machines at adequate sample budgets; exactness and coverage degrade as alphabet complexity rises; validation can reject many but not all false contextual mean candidates; variance-only baselines are essential; known-generator tables reduce oracle calls in bounded finite domains.

**Not supported:** a novel NRA algorithm beating conventional automata learners; generalization to real-world systems; lower total cost after discovery/build/storage; lower energy or memory than modern neural systems; transformer superiority; or independent external reproduction.

The next decisive experiments should compare the same task distributions against strong automata-learning baselines with matched oracle/query budgets, measure total discovery + build + storage + prediction cost, and test noisy/partial observations and distribution shifts. Any proposed NRA-specific method must beat those baselines on held-out tasks without sacrificing coverage or hiding abstentions.
