# NRA IP and disclosure-surface audit — 2027-01-01

## Purpose and limits

This is a factual repository-exposure inventory and risk-reduction checklist, not a legal opinion, patentability assessment, ownership determination, or guarantee against copying. It deliberately does not change the repository's visibility, license, publication status, branches, or history.

## Verified findings

1. The repository `MukeshFiroda01/wisdom-ai` is **public**, not private, according to GitHub repository metadata retrieved on 2027-01-01.
2. The default branch is `main`. The repository is not archived. The connected GitHub account has admin, maintain, push, and pull permissions.
3. The public `README.md` describes WISDOM's architecture, request flow, local-first/privacy design, model routing, memory technologies (ChromaDB and SQLite), FastAPI backend, browser frontend, optional Windows agent, and isolated NRA-X telemetry shadow. It also links to public roadmap/state documentation and provides setup instructions.
4. The README contains the public repository URL and an older clone URL using the previous GitHub username. This is a stale reference, not an access-control mechanism.
5. No root `LICENSE`, `LICENSE.md`, `COPYING`, `NOTICE`, `NOTICE.md`, `CITATION.cff`, or root/.github `SECURITY.md` was found at the paths checked on the default branch. The GitHub contents API returned 404 for each checked path. This is not proof that no third-party licenses or notices exist elsewhere in the tree.
6. Because the repository is public, source files, public branches, PRs, commit history, and public research notes should be treated as disclosed. Removing a file in a later commit would not erase prior public clones, forks, or Git history.
7. No external researcher has been contacted or given additional access as part of this audit.

## Immediate risk interpretation

- **Confidentiality:** Public repository visibility means confidentiality of committed material cannot be assumed. This includes research code, experimental protocols, and any unpatented implementation details already committed.
- **Copyright/licensing:** Absence of a detected repository license does not itself grant others permission to reuse copyrighted code. It also does not establish ownership, inventorship, patent rights, or freedom to operate. Third-party files and dependencies may have their own terms.
- **Prior disclosure:** Public GitHub commits and any public preprint/paper may be relevant to novelty and patent timing. Do not assume a later private branch restores novelty. Seek jurisdiction-specific IP advice before making patent-sensitive disclosures or filings.
- **Secrets:** This pass did not scan current files or full Git history for credentials, tokens, private keys, personal data, or accidentally committed secrets. No claim that the repository is secret-clean is made.

## Safe actions taken

- Created this audit on a separate research branch; no existing PR was merged, no branch was made private, no license was added or changed, and no source code was removed.
- No external outreach or disclosure was performed.
- Existing research PRs remain untouched.

## Required follow-up before sharing unpublished work

1. Run a full current-tree and Git-history secret scan using an established tool (for example, Gitleaks) in a local environment; rotate any exposed credential immediately, then follow the tool's remediation guidance. Do not paste secrets into issues or chat.
2. Inventory every public repository branch, tag, release, fork, PR diff, issue, workflow artifact, and linked paper/preprint that contains NRA material. Treat downloadable artifacts and cached forks as potentially persistent.
3. Review third-party source/data licenses and provenance, especially benchmark datasets and copied code. Dataset terms and helper-library licenses are distinct.
4. Create a dated authorship/contribution record: project origin, dated notebooks/design notes, commit mapping, experiment provenance, contributor roles, and external contributions. Preserve original records.
5. Decide with qualified IP counsel whether any remaining unpublished invention warrants a patent filing before further public disclosure. Do not retroactively rewrite commit history as an attempted substitute for legal protection.
6. If an external evaluator is later engaged, disclose only a frozen, minimum reproduction package. Agree on confidentiality, permitted use, publication, data handling, attribution, and ownership terms in writing first. Do not give repository admin or write access merely to reproduce an experiment.

## Current research and collaboration boundary

The preferred next step is internal technical progress. G7 can be internally reproduced and audited, but an internal run is not an unaffiliated independent reproduction. External G7 validation remains outstanding; the user currently has no known independent researcher and has asked not to contact anyone or disclose unpublished material without further explicit approval.

## Audit completeness

This is a first-pass metadata and selected-path check only. It has **not** yet inspected all branches, releases, forks, PR artifacts, commit history, every file, third-party notices, or the external preprint's licensing and disclosure implications. Do not describe it as a complete IP/security audit.
