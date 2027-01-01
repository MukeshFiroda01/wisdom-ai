# G4 external-domain extension protocol

## Purpose

Extend the existing bounded three-synthetic-domain shared-OLS result without silently redefining it. The existing result remains valid only for its stated scope. This protocol is a proposed confirmatory extension; no external-domain result is claimed yet.

## Core question

Can the same frozen NRA discovery/reuse mechanism, with no domain-specific learner fork, improve prediction or decision quality on at least three structurally independent, independently defined domains?

## Required freeze before data access

1. Freeze the exact discovery, representation, reuse, abstention and update code by commit SHA.
2. Freeze preprocessing rules, missing-data policy, feature-selection policy, random seeds, hyperparameter search budget and stopping criteria.
3. Freeze one shared mechanism API. Domain adapters may translate schemas and define target/metric only; they may not introduce domain-specific learning rules.
4. Pre-register each dataset, split, target, primary metric, baseline, sample/compute budget and exclusion rule.
5. Keep a clean external test split inaccessible during mechanism and adapter development.

## Domain selection

Choose three domains with different data-generating structures, not three variants of the same synthetic linear regression:
- one tabular observational/intervention dataset;
- one temporal or dynamical dataset;
- one sequential decision or control dataset.

At least two should be public real-world datasets with independent provenance. A synthetic domain may be retained as a debugging control, but does not substitute for an independent external domain.

## Evaluation

For each domain report:
- zero-shot performance before domain-specific adaptation;
- performance after a predeclared, equal-budget adaptation phase;
- conventional domain-specific baseline and simple global baseline;
- equal training examples, compute, wall time and tuning budget;
- paired per-seed/task outcomes and cluster-aware 95% intervals;
- calibration, abstention, failure and missing-data rates;
- exact code/data/split hashes and raw per-example outputs.

A domain counts only if the unchanged mechanism executes successfully and beats its predeclared baseline on the primary metric with a positive lower confidence bound. Report all failures and negative domains.

## Anti-leakage controls

- Dataset-level train/validation/test separation; no random row split when entities or time series create dependence.
- Fit preprocessing and normalization on training data only.
- No target leakage through feature construction, identifiers, temporal windows or intervention assignment.
- Freeze domain adapters before unsealing test outcomes.
- Run a negative-control/shuffled-target check.

## Decision boundary

Passing this extension would support transfer of the frozen NRA mechanism across the declared three domains. It would not establish universal transfer or causality outside the tested settings. Do not upgrade G4 until all three domain reports and raw artifacts are independently reproducible.
