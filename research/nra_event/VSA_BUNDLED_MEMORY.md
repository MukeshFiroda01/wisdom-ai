# Vector-symbolic bundled memory experiment

## Question

How does associative retrieval accuracy change as more role/value records are
bundled into a single bipolar hypervector, and how robust is retrieval to
corruption of the bundled representation?

## Representation

Each role and value is a bipolar vector in ({-1,+1}^d). Binding uses
elementwise multiplication:

[
b_i=r_iodot v_i
]

Bundling uses integer addition:

[
B=sum_{i=1}^{k}b_i
]

To retrieve a value for role (r_j), unbind with the same role vector and
choose the codebook value with maximum dot-product similarity:

[
hat v_j=argmax_{vin V}
v^	op(Bodot r_j)
]

The experiment sweeps vector dimension, bundle cardinality, and corruption
fraction. It reports exact retrieval accuracy and the payload of role,
value, and bundle vectors.

## Limitations

This is a small VSA/HDC baseline, not a new representation. It assumes the
role and value codebooks are available to the decoder. It does not include
codebook construction cost, index overhead, exact dictionary memory, or
hardware-specific energy. The reported payload is raw vector storage only.
Do not interpret it as a fair total-memory win over symbolic dictionaries.

## Reproduction

```bash
python -m pytest -q tests/research/test_nra_event_vsa_memory.py
python -m research.nra_event.benchmark_vsa_memory --dimensions 512 1024 2048 --records 2 4 8 --noise 0 0.01 0.05
```
