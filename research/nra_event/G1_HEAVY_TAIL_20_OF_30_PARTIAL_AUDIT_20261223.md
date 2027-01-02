# G1 heavy-tail verifier audit — partial 20/30-seed artifact inspection

Inspection timestamp: 2026-12-23 13:43 UTC  
Workflow run: `51325525076`  
Branch/commit: `research/nra-g1-sharded-audits` / `336356195ef463667f86114b11c768960b67f181`  
Protocol: 30 predeclared seeds, 20 tasks per family per seed, train=500, validation=2,000, standardized Student-t noise (df=3), correlated context features 0 and 5 (rho=0.85), alpha=0.05.  
Status at inspection: 20 of 30 seed artifacts downloaded and parsed; 10 seed artifacts remain outstanding. This is a partial aggregate only.

## Pooled counts from the 20 inspected seed artifacts

| Family | Requested | Proposed / tested | Abstained | Verifier accepts | Rate |
|---|---:|---:|---:|---:|---:|
| true_switch | 400 | 373 | 27 | 373 | full mechanism recovered 373/400 = 93.25% of requested tasks |
| variance_only | 400 | 311 | 89 | 13 | false acceptance 13/311 = 4.1801% of tested proposals |
| variance_distinct_correlated | 400 | 294 | 106 | 13 | false acceptance 13/294 = 4.4218% of tested proposals |

All 373 proposed true-switch candidates were verifier-accepted and matched the full mechanism in these artifacts. This does not compensate for 27 discovery abstentions. Both null families exceed the frozen 1% false-discovery floor in this partial sample. The final 10 seeds may change estimates but must not be presumed to rescue the gate.

## Interpretation

- G1 remains failed; no gate status change.
- Do not interpret the null-family rates as unconditional task-level rates: denominators above are independently tested proposals. Report proposal coverage and false acceptance separately.
- Do not pool this partial run with the earlier 29/30-seed audit; this is a distinct workflow run and commit.
- The final aggregate must include all 30 predeclared seeds, explicit missing-shard accounting, seed-cluster uncertainty, and the fixed acceptance criteria.
- No threshold, alpha, task count, or denominator was changed.

## Artifact hashes

SHA-256 values below are for the downloaded ZIP files. Artifact names identify the seed.

| Seed | SHA-256 |
|---|---|
| 20261231 | bc425438ae4e58da695f85a03483b0b5f690fdb92732bbb1388d974890661825 |
| 20270101 | da777eba7586508601feec500a3e4a20d168c9e53b24938e20c832c766775174 |
| 20270102 | e2e6b2b6673d364af9c5a54dceef68e1eb0ab6a929708f7f04ca05c951860708 |
| 20270103 | 37169a5b6f2e2723c1dd5e425965a16d2c2684e18917b3855a955668ae0d3d46 |
| 20270104 | 59a89e6bcfafd660c9a5d82de63469138c927c918b91ab151d49533d2352c091 |
| 20270105 | 237d325e33655bab3bf81b74f5a5208c2bcd1beb533d11bb703a889cc60514e3 |
| 20270106 | df51619bd1453fb94a1a2a46ed91c6c66c179a76e72ad89335269b3fefe0a151 |
| 20270107 | 4e960770f3222dd600841b6d7ce016036d8fdd45034fe42ab84c86db5c661a93 |
| 20270108 | 295fad1e66df050db16badac65f969a2a01a23c3b6b44f085d11f6bc7c61cbbc |
| 20270109 | da1da7960a4fa62e766fb343a4760b79604343c8a247b9abb335fe91dbf3f653 |
| 20270110 | 1b75fef6f1a9e4da3fdbd823982583aa2f00fc0e1faee649a7b8c53cb8396344 |
| 20270111 | 44b6a9313f82bc94572489a80de8329ae7d4e72637b5499c0c1c0b2c8b7f00c6 |
| 20270112 | 6bfc9f0c333d3ad74a2440d14547ca9eac9791cc9c3e1da727e34cfefda0fe8e |
| 20270113 | e6be2aeb16844ca5f694e089079bfbb5c3083e8004590e612de5bf1bbef5448a |
| 20270114 | d5da1ea106aba1d0185cdfb8af629f3bfc72da45799b816de4d852b63ec989f0 |
| 20270115 | e4832f6cf82fb27b474cee17662196d088e03eae9613f55279f88f694d013d30 |
| 20270116 | 26f0838af266b7df0053e8a72da659d6d511f9795de15bde899e06a403ab187a |
| 20270117 | b6a6ee46925b3ac077e838703bd2ebc71f82207371a5c5be90a6333c2af4b9c6 |
| 20270118 | 098826a43834ff37c28df5ea25e79ef26998c1e716313fd4a3ed459ca8582294 |
| 20270119 | 9d0fcf27af3e969ce5fb9510ce9250ca3f7d834f89f8138aab461ef62d44ef08 |
