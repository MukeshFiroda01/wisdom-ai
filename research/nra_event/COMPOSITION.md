# Compositional relational inference

This is the second NRA primitive experiment. It tests whether learned local
relationships can be composed at inference time to answer a query that was
never stored as a direct edge.

The sparse system performs bounded breadth-first traversal over outgoing
relationships. The dense reference stores the same graph in an N-by-N boolean
matrix and scans all possible destinations for each expanded node. Query
source-target pairs are selected only when there is a two-edge path and no
direct source-target edge.

Run:
    python -m research.nra_event.composition --sizes 128 256 512 --degree 3 --queries 100
    pytest tests/research/test_nra_event_composition.py -q

Interpretation:
- A correct result demonstrates composition of explicit graph relations.
- It does not demonstrate causal reasoning, natural-language understanding,
  learning latent concepts, or general intelligence.
- The dense baseline is a transparent full-row scan, not optimized sparse
  graph libraries or hardware-accelerated matrix operations.
- Positive rate and query generation are reported so a trivial all-true result
  cannot be mistaken for broad generalization.
- Next compare against CSR/CSC sparse graph traversal and optimized dense
  kernels, then evaluate noisy, uncertain, changing, and partially observed
  relations.


## Balanced evaluation correction

The query set now contains equal numbers of positive and negative examples.
Positive examples have a two-hop path but no direct edge. Negative examples
have no path within the configured depth. The reported positive fraction makes
the class balance explicit; exact query accuracy is evaluated against these
labels. This prevents a benchmark made entirely of reachable pairs from being
misread as generalization accuracy.
