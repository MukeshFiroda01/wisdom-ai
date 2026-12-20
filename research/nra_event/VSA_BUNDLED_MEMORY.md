# Vector-symbolic bundled memory experiment

## Question
How does associative retrieval accuracy change as more role/value records are bundled into one bipolar hypervector, and how robust is retrieval to corruption?

## Representation
Each role and value is a bipolar vector in {-1,+1}^d. Binding uses elementwise multiplication, bundling uses integer addition, and retrieval unbinds with the role vector before choosing the maximum dot-product value codebook match.

## Corruption definition
A corruption fraction applies to the nonzero coordinates of the integer bundle. Zero coordinates have no sign to invert and are excluded from the denominator. The number flipped is the nearest integer to the requested fraction times the number of nonzero coordinates.

## Multi-seed reporting
The benchmark runs five independent default seeds (23, 31, 47, 59, 71). It reports each seed's accuracy, mean, between-seed standard deviation, and an approximate 95% normal confidence interval over seed-level accuracies. This interval is descriptive, can be imprecise with few seeds, and is not a per-query binomial interval.

## Storage comparison
The benchmark compares pickle protocol 5 serialized sizes for an exact Python dictionary and the complete VSA payload (roles, values, bundle). Both VSA codebooks are included. The ratio is VSA bytes divided by exact-dictionary bytes; above 1 means VSA uses more serialized bytes in that case.

This is persistent serialization size, not Python heap/RAM, construction cost, query latency, or energy.

## Limitations
This is a small VSA/HDC baseline, not a new representation. It assumes role and value codebooks are available to the decoder. No total-memory, speed, or energy advantage is assumed.

## Reproduction
Run:
python -m pytest -q tests/research/test_nra_event_vsa_memory.py
python -m research.nra_event.benchmark_vsa_memory --dimensions 512 1024 2048 --records 2 4 8 --noise 0 0.01 0.05 --seeds 23 31 47 59 71
