from __future__ import annotations

import pytest

from research.nra_event.vsa_memory import (
    encode_bundled_memory,
    evaluate_retrieval,
    flip_bundle_bits,
)


def test_bundled_memory_recovers_small_clean_set():
    memory = encode_bundled_memory(
        ((0, 4), (1, 9), (2, 12)), dimension=4096, seed=4
    )
    assert [memory.retrieve(i) for i in range(3)] == [4, 9, 12]


def test_retrieval_benchmark_is_reproducible_and_reports_payload():
    first = evaluate_retrieval(
        dimension=2048, record_count=4, trials=20, seed=13
    )
    second = evaluate_retrieval(
        dimension=2048, record_count=4, trials=20, seed=13
    )
    assert first == second
    assert first["queries"] == 80
    assert first["vector_payload_bytes_per_bundle"] > 0
    assert 0.0 <= first["retrieval_accuracy"] <= 1.0


def test_invalid_duplicate_roles_and_noise_are_rejected():
    with pytest.raises(ValueError):
        encode_bundled_memory(((0, 1), (0, 2)))
    memory = encode_bundled_memory(((0, 1),), dimension=128)
    with pytest.raises(ValueError):
        flip_bundle_bits(memory, 1.5)
