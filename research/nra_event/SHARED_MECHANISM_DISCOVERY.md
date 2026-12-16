# Shared Mechanism Discovery: Experimental Specification

## Research question

Can a learner infer a small library of reusable computational mechanisms from multiple input/output tasks, then solve held-out tasks by composing those mechanisms with less data, storage, or computation than learning each task independently?

This is a testable subproblem of NRA. It is not evidence of general intelligence, and it does not assume that a non-transformer architecture will win.

## Core hypothesis

A family of tasks may share latent mechanisms. If the learner can identify those mechanisms and their valid composition rules, it may amortize discovery across tasks. The advantage must survive held-out task combinations and matched-information comparisons.

## First controlled task family

Use deterministic scalar/vector programs assembled from a small operator vocabulary:

- affine maps: NaN