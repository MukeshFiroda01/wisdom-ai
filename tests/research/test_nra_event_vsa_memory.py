from __future__ import annotations
import pytest
from research.nra_event.vsa_memory import (encode_bundled_memory, evaluate_retrieval,
    evaluate_retrieval_multiseed, flip_bundle_bits)

def test_bundled_memory_recovers_small_clean_set():
    memory = encode_bundled_memory(((0, 4), (1, 9), (2, 12)), dimension=4096, seed=4)
    assert [memory.retrieve(i) for i in range(3)] == [4, 9, 12]

def test_retrieval_benchmark_is_reproducible_and_reports_payload():
    first = evaluate_retrieval(dimension=2048, record_count=4, trials=20, seed=13)
    second = evaluate_retrieval(dimension=2048, record_count=4, trials=20, seed=13)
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

def test_full_corruption_flips_every_nonzero_coordinate_only():
    memory = encode_bundled_memory(((0, 1), (1, 2)), dimension=128, seed=8)
    corrupted = flip_bundle_bits(memory, 1.0, seed=4)
    nonzero = memory.bundle != 0
    assert (corrupted.bundle[nonzero] == -memory.bundle[nonzero]).all()
    assert (corrupted.bundle[~nonzero] == 0).all()

def test_multiseed_summary_is_reproducible_and_has_bounded_interval():
    kwargs = dict(dimension=512, record_count=3, trials=5, noise_fraction=0.01, seeds=(2, 5, 9))
    result = evaluate_retrieval_multiseed(**kwargs)
    lo, hi = result["approximate_95_percent_ci"]
    assert result["seed_count"] == 3
    assert lo <= result["mean_retrieval_accuracy"] <= hi
    assert result == evaluate_retrieval_multiseed(**kwargs)


def test_benchmark_rejects_unreachable_record_count_and_boolean_noise():
    with pytest.raises(ValueError, match="32-role"):
        evaluate_retrieval(dimension=128, record_count=33, trials=1)
    with pytest.raises(ValueError, match="noise_fraction"):
        evaluate_retrieval(dimension=128, record_count=2, trials=1, noise_fraction=True)


def test_encoder_rejects_invalid_dimensions_and_malformed_pairs():
    with pytest.raises(ValueError, match="dimension"):
        encode_bundled_memory(((0, 1),), dimension=1)
    with pytest.raises(ValueError, match="pair"):
        encode_bundled_memory(((0, 1, 2),))  # type: ignore[arg-type]


def test_multiseed_rejects_non_integer_seeds():
    with pytest.raises(ValueError, match="integer"):
        evaluate_retrieval_multiseed(dimension=128, record_count=2, trials=1, seeds=(1, 2.5))  # type: ignore[arg-type]


def test_storage_comparison_includes_complete_vsa_codebooks():
    from research.nra_event.vsa_memory import compare_serialized_storage
    pairs = ((0, 4), (1, 9), (2, 12))
    memory = encode_bundled_memory(pairs, dimension=256, value_count=16, seed=7)
    result = compare_serialized_storage(memory, pairs)
    assert result["exact_dictionary_bytes"] > 0
    assert result["vsa_full_payload_bytes"] > 0
    assert result["includes_vsa_role_and_value_codebooks"] is True
    assert result["vsa_to_dictionary_size_ratio"] == result["vsa_full_payload_bytes"] / result["exact_dictionary_bytes"]
