# G2 benchmark and baseline reuse audit

**Decision date:** 2027-01-01  
**Purpose:** avoid rebuilding established program-synthesis infrastructure while preventing unlicensed data use and unfair comparisons.

## Executive decision

1. **PSB2 data: dataset rights verified for v1.0.1.** The public Zenodo record's Rights section explicitly links to the MIT License. This is the dataset license; it is not inferred from the optional `psb2-python` helper's separate EPL-2.0 code license. The adapter records MIT and the record DOI/URL. The raw edge/random data files are still hashed at run time so each downloaded snapshot is identifiable.
2. **SyGuS-Org/benchmarks: do not import yet.** It is a mature community collection, but the repository has no root LICENSE file and its own README warns of errors and duplicates. Each benchmark's provenance and rights would need separate review.
3. **DreamCoder: candidate library-learning comparator, not a drop-in dependency.** The correct research repository is `ellisk42/ec`, not the unrelated GoDiao/DreamCoder desktop workspace. It has an MIT text file, but the copyright line names Google LLC / AngularJS rather than the DreamCoder authors; this provenance anomaly needs clarification before copying or vendoring. It is a hybrid Python/OCaml system with git submodules and an old dependency stack (Python packages pinned to 2019-era versions, NumPy 1.16.4, SciPy 1.3.0, PyTorch 1.1.0). Its documentation says the recognition model can be disabled with `useRecognitionModel=False`, leaving the DSL/solver path. Evaluate only in an isolated environment after license and build feasibility checks.
4. **`shack/synth`: strongest current isolated non-neural solver candidate for a narrow task subset.** The source repository has an MIT license and a compact modern Python package requiring Python >=3.12, Z3, Tyro and tinysexpr. It combines CEGIS with length-bounded exact synthesis, supports SyGuS input and SMT sorts, and has built-in benchmark modules. It is loop-free and formal-spec driven; it is not a library learner and cannot be treated as an apples-to-apples NRA comparator on tasks requiring loops/state or when it receives stronger specifications than NRA.
5. **No dependency is added to NRA's runtime.** Any baseline runs in a separate environment and reports its own installation, CPU, memory, and discovery costs.

## Evidence and compatibility

| Candidate | Reuse classification | Fit | Blocking issues / conditions |
|---|---|---|---|
| PSB2 v1.0.1 | Adapt (adapter exists), dataset rights verified | 25 general program-synthesis problem families; edge and random examples; recommended all-edge training protocol | Zenodo record page lists MIT under Rights/License. The optional helper remains EPL-2.0 and is not imported. Pin downloaded file hashes in each run. |
| SyGuS-Org/benchmarks (`13c8deb68a873635879c9a69bc78caebd340f646`) | Existing collection, not yet authorized | Formal SyGuS tasks and public competition history | No root LICENSE found; README warns of duplicates/errors; audit each selected file and track. |
| DreamCoder `ellisk42/ec` (`cb0e63f5c33cd2de360b791038b0f5272750270e`) | Adapt / isolate | Actual wake-sleep library learning; can disable neural recognition model and test symbolic library learning | MIT notice's copyright-holder mismatch; OCaml 4.06.1-era toolchain, git submodules, old Python stack, high integration and maintenance cost. Do not vendor into NRA. |
| `shack/synth` (`556b529433d0f4b73c9cd5c05671528fa48458ed`) | Integrate as isolated comparator after task-fit audit | MIT; Python >=3.12; Z3-based CEGIS and shortest loop-free synthesis; non-neural; benchmark harness included | Formal specs rather than raw demonstrations; loop-free scope; task/benchmark provenance and license must be checked per source. No direct GCD/loop support assumed. |
| Existing NRA bounded-loop synthesizer | Existing | Uses the current demonstration/task interface for the PSB2 GCD pilot | One task family only; no evidence yet for shared-library selection or 200 unseen task families. |

## Fair-comparison requirements

A baseline is eligible only when:
- it receives the same training demonstrations and no hidden formal specification or task labels unavailable to NRA;
- its allowed operator grammar, constants, loops/recursion, type system, and execution limits are stated;
- it is evaluated on the same predeclared unseen task family/split;
- training/discovery, compilation, library construction, and per-task evaluation costs are all included;
- all failures, timeouts, unsolved tasks and invalid programs count against it;
- any baseline-specific tuning is performed on a separate tuning set, not the final held-out tasks.

For `shack/synth`, the fair route is to select only pure, loop-free integer/bit-vector tasks expressible as finite I/O constraints in its SyGuS/SMT interface. First build a small adapter and verify equivalence on hand-checked examples; do not claim a G2 comparison until this adapter and the task mapping are validated. It cannot be silently substituted into the current GCD pilot.

For DreamCoder, first run its published list/text domain example in a separate environment, then define an identical task grammar and disable recognition-model training for the symbolic-only ablation. Record all OCaml/Python build and runtime costs. Its learned library is the closer comparator to NRA's reuse claim, but its default neural recognition path must not be conflated with the symbolic-only run.

## Next concrete work

- Run the bounded one-family GCD pilot now that the official dataset record's MIT license is verified; preserve the one-family scope and do not present it as G2 acceptance.
- Keep the explicit unverified-rights override limited to local synthetic fixtures; research runs use the recorded MIT license.
- Build a compatibility proof-of-concept for `shack/synth` on a small, independently specified loop-free subset; pin the external commit and environment in the report.
- If DreamCoder's license provenance can be clarified, run an isolated symbolic-only feasibility test. Otherwise do not copy its code.
- Preserve the existing G2 requirement: 200 genuinely unseen tasks and >=95% exact performance. A 2,000-row test split from one problem family is not 200 unseen tasks.

## Primary sources

- PSB2 Zenodo record: https://zenodo.org/records/5084812
- PSB2 authors' benchmark page: https://www.cs.hamilton.edu/~thelmuth/PSB2/PSB2.html
- PSB2 optional Python helper (its EPL-2.0 license is for the helper code): https://github.com/thelmuth/psb2-python
- SyGuS benchmark collection and its caveat: https://github.com/SyGuS-Org/benchmarks
- DreamCoder research implementation: https://github.com/ellisk42/ec
- DreamCoder architecture (hybrid Python/OCaml and recognition network): https://github.com/ellisk42/ec/blob/master/docs/software-architecture.md
- Loop-free CEGIS synthesis baseline: https://github.com/shack/synth


## Additional bounded version-space artifact — depth 2

A separate `NRA research primitive tests` workflow run produced an `active-version-space-benchmark` artifact:
- Run: `53094951383`, branch `research/g5-bounded-prefix-confirmatory-20261227`, head `e9be7f04449e64710490a4ee792afea417bbd209`.
- Artifact ID: `18389845922`; ZIP SHA-256 `9e30e222d317d9aa017230c9dd81a412460567c60b55579c13790b6ebd6f977e`.
- Raw JSON SHA-256 `d844f685a983696cfc211ead72c95350eea7e608a4d83231528d39e1f79ab908`.
- 100 synthetic tasks, depth 2, 9 operators in the known DSL, 2 demonstrations/task, query pool 40, 16 independent signature probes, 100 held-out examples/task.

The active, fixed-order, behavior-uniform and MDL-behavior policies each achieved 100/100 held-out exact tasks. Active used a mean 0.20 oracle queries/task versus 0.26 for fixed order (23.08% fewer). It evaluated 28,419 programs versus 29,209 for fixed order. However, measured end-to-end wall time was 0.4993 ms/task for active versus 0.4979 ms/task for fixed order: no wall-time improvement was observed in this small run. Python heap profiling was disabled.

This is additional bounded evidence for query-selection behavior in a known depth-2 DSL. It is not an independent task-family benchmark, does not test open-ended primitive invention, does not establish whole-pipeline cost savings, and cannot pass G2. The workflow was still running later benchmark steps when inspected; this artifact represents only the completed version-space step.


## 2027-01-01 public-record rights verification

The current Zenodo record for DOI `10.5281/zenodo.5084812`, version 1.0.1, displays `MIT License` under its `Rights -> License` section: https://zenodo.org/records/5084812. The page also identifies the release as the PSB2 dataset and states that version 1.0.1 only changes CSV quoting, not the underlying data. This resolves the earlier API-metadata ambiguity: the structured metadata lookup omitted a license value, but the public record page explicitly supplies the MIT license link. The adapter therefore records `MIT` as the dataset license and no longer requires a maintainer-only repository variable before its bounded pilot can run.

The optional `thelmuth/psb2-python` project remains EPL-2.0 as software. Its code is not imported by NRA. The adapter still records SHA-256 for the actual edge and random JSONL files downloaded from the PSB2 data host; those hashes, plus the DOI/version and split seed, are required in any benchmark artifact. The pilot remains a single GCD-family diagnostic with a specialized `math.gcd` reference, not a fair general synthesis comparison and not the 200-unseen-task G2 experiment.
