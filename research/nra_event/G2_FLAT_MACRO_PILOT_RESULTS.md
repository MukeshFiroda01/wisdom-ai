# G2 flat-macro 432-program pilot: result and decision

Date: 2026-12-30
Protocol: five independent seeds; 72 ordered non-identical operator-pair motifs; 432 unique held-out three-operator programs; six training examples and eight held-out examples per program; nine-operator supplied DSL. The candidate library is induced from training programs only. Held-out programs are not used for selection.

## Result

| Metric | Conventional BFS baseline | Shared flat-macro library |
|---|---:|---:|
| Mean exact held-out rate | 96.44% | 90.37% |
| Seed-bootstrap 95% CI | [95.51%, 97.18%] | [89.31%, 91.48%] |
| Seeds at or above 95% | n/a | 0/5 |

Paired library-minus-baseline difference: **−6.06 percentage points**, seed-bootstrap 95% CI **[−7.27, −5.23] pp**.

The library learned a median of 23 macros per seed. Generator motif recall was **29.44%**; expanded macro precision was **91.36%**. Candidate-set examination averaged 176,904 per seed.

## Interpretation

This is a clear negative result for the current shared-library induction method on this bounded benchmark:
- the shared library underperforms conventional enumerative synthesis;
- none of the five seeds reaches the frozen 95% exactness floor;
- the paired confidence interval is wholly below zero;
- low motif recall indicates that the selector is failing to recover most intended reusable motifs, even though the precision of selected macros improved after disallowing nested macro symbols.

The five-seed result is a diagnostic pilot, not the full confirmatory G2 evaluation. It does not establish the final 200-task gate decision by itself, but it is sufficient to reject the claim that the current flat-macro change has solved G2.

## Decision

**Do not nominate this configuration for a G2 pass. Do not lower the 95% criterion.**

Next research should focus on why the multi-task selector misses intended motifs (candidate generation coverage, exact-fit ambiguity, and selection objective) and must compare any new selector against the same conventional BFS baseline on disjoint held-out programs. Discovery/search costs must remain reported; improvements in macro count or query count alone are not success.

Source artifact: GitHub Actions artifact `nra-g2-432-composition-coverage-pilot`, run `52668601955`, artifact ID `18241396142`.
