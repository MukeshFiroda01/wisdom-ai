# Reusable primitive library — initial synthetic experiment

## Question

Can recurring subprograms discovered across separate tasks be packaged into reusable primitives, then used to encode unseen programs with lower total description cost?

## Method

`program_library.py` implements a deterministic compression-based library learner:

1. Count recurring contiguous subprograms in a corpus of synthesized programs.
2. Estimate net description savings as `frequency * (phrase_length - 1) - phrase_length`.
3. Extract the highest-saving phrase and replace non-overlapping occurrences with a new symbol.
4. Repeat up to a fixed library-size limit.
5. Encode held-out programs using the longest matching expanded library definition.
6. Expand encoded programs and require exact reconstruction.

The benchmark deliberately generates programs from three recurring two-operator motifs and a varying third operator. The held-out set uses the same motif distribution but independent random samples.

## Initial local reproduction

| Metric | Result |
|---|---:|
| Training programs | 60 |
| Held-out programs | 40 |
| Held-out original operator tokens | 120 |
| Encoded held-out tokens | 53 |
| Library definition tokens | 30 |
| Total encoded + library tokens | 83 |
| Net token savings | 37 |
| Description-cost reduction | 30.8% |
| Exact held-out reconstruction | 40/40 |

This is an initial local reproduction of the benchmark logic, not yet a confirmed GitHub Actions result. It is a deliberately favorable synthetic distribution with recurring motifs. It does not demonstrate that useful primitives can be discovered from arbitrary tasks, nor that runtime or memory improves.

## Critical limitations

- Programs are symbolic operator sequences; the primitive vocabulary is still hand-authored.
- The benchmark task generator intentionally reuses motifs, so it tests recovery of recurring structure rather than open-ended abstraction discovery.
- Description length is only a proxy for storage/computation; executing a learned primitive still expands to its underlying operations in this prototype.
- A shorter program is not necessarily faster unless the primitive is compiled, cached, or executed as a genuinely cheaper operation.
- No neural, grammar-learning, or minimum-description-length baseline has yet been compared under matched conditions.

## Next falsification tests

1. Randomize operator frequencies and remove recurring motifs; the learner should not invent a profitable library.
2. Increase grammar size and program length.
3. Add noisy or partially observed task examples.
4. Measure inference operations and wall time, not just token count.
5. Compare against no-library synthesis, hand-designed libraries, and a frequency-based compression baseline.
6. Test whether learned primitives transfer to a new task family, not merely new samples from the same generator.
