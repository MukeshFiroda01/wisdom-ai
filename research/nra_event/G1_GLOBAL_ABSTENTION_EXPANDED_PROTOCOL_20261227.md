# G1 paired global-baseline diagnostic expansion

The strict versus permissive pooled-global baseline comparison is expanded to 30 independent seeds and 20 tasks per null/true-switch family per seed (600 true-switch tasks and 3,600 null-control tasks total). Both methods receive paired samples and share the same regional fits, BIC margin, and independent verifier; only the ambiguous-global-baseline permission changes. This is a method diagnostic, not an official G1 pass. The aggregate must report coverage, abstention reasons, exact full-mechanism recovery, false acceptance among all null tasks and among verifier-tested proposals, and seed-cluster uncertainty.


## Execution integration

The existing research workflow now runs the paired audit as 30 independent seed shards (20 tasks per family per seed), with eight-way parallelism and a strict aggregator that requires all expected seed shards exactly once. The complete design contains 600 true-switch tasks and 3,600 null-control tasks. Every shard preserves the paired strict/permissive comparison. Aggregation is seed-clustered rather than treating all tasks as independent.

This is a sensitivity/abstention diagnostic only. Even if permissive mode recovers more true switches, G1 still requires the separate frozen full-mechanism exact-recovery floor and <=1% false-discovery floor. A diagnostic improvement cannot itself pass G1.

PR validation runs also aggregate all 30 shards; missing or duplicate seed shards fail aggregation. This avoids treating a collection of unaggregated per-seed artifacts as a completed diagnostic.
