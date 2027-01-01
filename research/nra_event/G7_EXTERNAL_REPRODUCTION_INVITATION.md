# G7: independent reproduction invitation

## Purpose

We invite an unaffiliated research group to independently reproduce the archived **negative robustness result** in the NRA G6 compositional finite-state-machine experiment.

This is a replication request, not a request to endorse NRA. The reference result failed the predeclared 80% robustness-retention criterion at all three stress levels. A valid reproduction may confirm or contradict the reported result.

## Frozen materials

- Repository: https://github.com/MukeshFiroda01/wisdom-ai
- Frozen commit: `167f6f85f243f96105a4031a4c91e4b957ffdf14`
- Existing instructions and exact command: `research/nra_event/G7_G6_NEGATIVE_RESULT_REPRODUCTION.md`
- Reference workflow: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52754011349
- Reference raw artifact SHA-256: `098a4f446220dfc5ed8bda184ca1789e45180b21538b11f9a3b73133ab6209a3`

## Independence requirements

The reproducing group should:
1. Have no authorship, implementation, or analysis role in the original experiment.
2. Use its own machine/account and clean clone.
3. Run the frozen commit without modifying source, seeds, generator, learner, split rules, noise levels, or metrics.
4. Preserve raw output, logs, exit status, environment, and SHA-256.
5. Report failures and deviations rather than silently repairing them.

The repository owner must record the group's public institutional or project affiliation, the identity of the independent operator, and a concise conflict-of-interest declaration. Do not collect private credentials or unnecessary personal information.

## What to compare

Report all six predeclared retention intervals:
- Primary direct comparator at 1%, 5%, and 10% noise.
- Output-bit-budget-matched direct-final-only comparator at 1%, 5%, and 10% noise.

Also report the gate decision, exact task/seed coverage, and train/test overlap audit. Do not select only the most favorable comparator or stress level.

## Tolerance must be agreed before execution

The existing relative ±20% comparison is not mathematically suitable for negative or near-zero retention estimates. Before the independent group runs or reveals its result, the evaluator and group must agree on an absolute/normalized comparison rule for all six interval endpoints and the binary gate decision. The rule must preserve the original 80% G6 retention threshold; it must not be tuned after seeing the reproduction.

If no defensible tolerance can be agreed in advance, report exact numerical differences and uncertainty intervals without declaring a formal ±20% reproduction pass/fail.

## Suggested invitation

> We are seeking an independent reproduction of a small, fully specified synthetic robustness experiment. The reference result is negative: the method did not retain the predeclared 80% clean-condition advantage under the tested stress conditions. The repository contains a frozen commit, clean-clone command, environment record, raw artifact hash, and evaluation fields. We ask an unaffiliated group to run the experiment unchanged, publish the raw output and environment, and report whether the result is reproduced. No positive conclusion or endorsement is expected. Please disclose any conflicts and agree on the comparison tolerance before running.

## Status

**Not yet independently reproduced.** This document prepares the request but does not itself satisfy G7. G7 remains open until an unaffiliated group executes the frozen experiment and its raw output is independently reviewed.
