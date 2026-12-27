# G7 external reproduction handoff

## Purpose

This is an execution checklist for an independent research group. It is not evidence that reproduction has occurred. The original authors must not count their own clean rerun, a second GitHub Actions job, or a second machine under the same project account as an independent group.

## Before the independent run

1. Freeze the exact 40-character source commit, generator commit, dataset version, license/rights statement and dataset SHA-256. For an external dataset, include the exact downloaded dataset file at a manifest-relative path and list the same path/checksum in the artifact inventory; schema-v2 validation verifies the bytes and rejects path traversal.
2. Freeze the full protocol: task sampling, train/validation/test splits, seeds, baselines, metrics, thresholds, exclusions, failure handling and bootstrap unit.
3. Publish the exact command as an argv array, not an undocumented shell history.
4. Publish an immutable OCI image digest and dependency lockfile SHA-256. Record Python implementation/version, NumPy/SciPy/BLAS versions, BLAS thread variables, CPU model/count/architecture, OS and kernel.
5. Record the expected raw artifact filenames and SHA-256 checksums for the original run.

## Independent execution

The external group should:
- obtain the source and data independently from the frozen identifiers;
- verify source, generator, dataset and dependency-lock checksums before running; the dataset checksum must match the actual downloaded file, not only a recorded 64-character string;
- use a fresh environment and a separate execution account/organization;
- execute the frozen command without editing the algorithm, data, thresholds or acceptance criteria;
- preserve stdout, stderr, exit code, wall/CPU time, peak RSS, environment metadata and raw outputs;
- record all deviations and failures rather than silently repairing them.

## Comparison and decision

Compare the same primary estimand and uncertainty calculation. The existing G7 floor is reproduction within ±20% of the original reported primary result, unless the gate's pre-registered protocol specifies a stricter exact criterion. Report both point-estimate difference and interval overlap; interval overlap alone is not a substitute for the numerical tolerance.

A reproduction is successful only if:
- the external group is genuinely independent;
- source/data/protocol provenance is verified;
- the full run completes without hidden modifications;
- the primary result falls within the frozen tolerance;
- raw outputs and checksums are supplied for inspection.

A schema-v2 manifest validator passing is necessary evidence hygiene, not a reproduction. Until an external group completes and reports this process, G7 remains open.
