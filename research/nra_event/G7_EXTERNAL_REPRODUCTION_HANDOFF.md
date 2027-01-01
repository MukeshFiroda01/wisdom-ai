# G7 external reproduction handoff

**Start here:** [G7 reproducer quickstart](G7_REPRODUCER_QUICKSTART.md). It defines a low-friction, pinned clean-clone task using the finite-domain semantic-alias audit in PR #93. This is a benchmark-level reproduction task, not a claim that all NRA gates have been independently reproduced.


## Purpose

This is an execution checklist for an independent research group. It is not evidence that reproduction has occurred. The original authors must not count their own clean rerun, a second GitHub Actions job, or a second machine under the same project account as an independent group.

## Before the independent run

1. Freeze the exact 40-character source commit, generator commit, dataset version, license/rights statement and dataset SHA-256.
2. Freeze the full protocol: task sampling, train/validation/test splits, seeds, baselines, metrics, thresholds, exclusions, failure handling and bootstrap unit.
3. Publish the exact command as an argv array, not an undocumented shell history.
4. Publish an immutable OCI image digest and dependency lockfile SHA-256. Record Python implementation/version, NumPy/SciPy/BLAS versions, BLAS thread variables, CPU model/count/architecture, OS and kernel.
5. Record the expected raw artifact filenames and SHA-256 checksums for the original run.

## Independent execution

The external group should:
- obtain the source and data independently from the frozen identifiers;
- verify source, generator, dataset and dependency-lock checksums before running;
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


## Schema-v2 provenance manifest

For a synthetic benchmark, the manifest must bind the run to the exact generator bytes, not only a repository commit:

- `dataset.generator_path`: repository-relative path copied into the manifest bundle;
- `dataset.generator_commit`: immutable 40-character source commit;
- `dataset.generator_sha256`: SHA-256 of the exact generator file;
- an `artifacts` inventory entry for that generator path with the same SHA-256.

The validator resolves generator and artifact paths relative to the manifest directory and rejects traversal or symlink escapes. It reports malformed/unresolvable paths as validation errors rather than treating them as absent data.

For an external dataset, record its exact source URL, release/version, explicit license or rights statement, and archive SHA-256. A library wrapper's license does not establish the dataset archive's license.

Schema-v2 execution metadata must include the exact argv command, working directory, immutable OCI image digest, Python implementation, dependency-lock path and SHA-256, BLAS thread environment, CPU model/count/architecture and kernel. The artifact inventory must include the raw outputs, dependency lock and all source/data files needed to reproduce the run.

The validator only verifies the declared bundle's internal consistency. The independent group must still obtain and verify the frozen sources independently; a valid manifest is not proof that the external execution occurred.

## Machine-readable comparison report

After the external group completes, prepare a JSON report with the schema below and run:

`python -m research.nra_event.compare_independent_reproduction external-report.json`

Required fields:
- `independent_group.organization`, `public_contact_or_domain`, and `independence_attestation`;
- matching 40-character reference and reproduction commit IDs, distinct raw artifact paths relative to the report directory, raw artifact SHA-256 values, identical primary metric name, numeric point estimate, and a `metric_json_pointer` selecting that exact metric from each artifact;
- `relative_tolerance` no larger than 0.20.

The comparator verifies both raw artifact files against their declared SHA-256 values, rejects path traversal and symlink escapes, requires distinct artifact files and the same frozen source commit, and rejects metric-name mismatches, missing/invalid checksums, non-finite values, zero reference values, and any relative difference above the declared tolerance. Keep the report JSON beside both artifact files and use relative paths such as `reference.json` and `reproduction.json`. Use a JSON Pointer such as `/summary/alias_excess_program_count`; the comparator verifies that the declared numeric value equals the value extracted from the checksummed JSON artifact. It explicitly reports independence as `declared_not_authenticated`: a project reviewer must verify the group's affiliation and clean-clone execution evidence. Passing this numerical comparator alone never marks G7 passed.

The comparator assumes a positive-scale ratio metric whose relative difference is meaningful. For metrics with a meaningful zero or signed scale, preregister an appropriate absolute/normalized tolerance before seeing the external result; do not force the ratio formula onto such metrics.
