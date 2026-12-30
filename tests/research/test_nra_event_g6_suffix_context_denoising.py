import pytest

from research.nra_event.stateful_suffix_noise_tolerant import (
    suffix_majority_denoise,
    discover_suffix_denoised_edsm,
)


def test_suffix_context_zero_pools_by_current_event_and_uses_deterministic_tie_break():
    examples = [
        ((0, 1), (1, 0)),
        ((1, 1), (0, 1)),
    ]
    cleaned = suffix_majority_denoise(examples, context_length=0)
    assert cleaned[0][1][1] == 0
    assert cleaned[1][1][1] == 0


def test_suffix_context_preserves_inputs_and_rejects_invalid_traces():
    examples = [([0, 1], [0, 1]), ([1, 0], [1, 0])]
    before = [([*x], [*y]) for x, y in examples]
    first = suffix_majority_denoise(examples, context_length=1)
    second = suffix_majority_denoise(examples, context_length=1)
    assert first == second
    assert examples == before
    with pytest.raises(ValueError, match="non-negative"):
        suffix_majority_denoise(examples, context_length=-1)
    with pytest.raises(ValueError, match="one output"):
        suffix_majority_denoise([((0, 1), (0,))], context_length=1)


def test_suffix_denoised_edsm_handles_empty_and_valid_data():
    assert discover_suffix_denoised_edsm([], context_length=1) is None
    examples = [
        ((0, 1, 0), (0, 1, 0)),
        ((0, 1, 1), (0, 1, 1)),
        ((0, 1, 0), (1, 1, 0)),
        ((0, 1, 1), (0, 1, 1)),
    ]
    model = discover_suffix_denoised_edsm(examples, context_length=1)
    assert model is not None


@pytest.mark.parametrize(
    "examples",
    [
        [((0.9, 1), (0, 1))],
        [((0, True), (0, 1))],
        [((0, 1), ("1", 0))],
    ],
)
def test_suffix_denoiser_rejects_silent_symbol_coercion(examples):
    with pytest.raises(ValueError, match="symbols must be integers"):
        suffix_majority_denoise(examples, context_length=1)


def test_suffix_denoiser_accepts_integral_numpy_symbols():
    import numpy as np

    examples = [(np.asarray([0, 1], dtype=np.int64), np.asarray([1, 0], dtype=np.int64))]
    cleaned = suffix_majority_denoise(examples, context_length=1)
    assert cleaned == (((0, 1), (1, 0)),)


def test_hierarchical_suffix_backoff_shrinks_sparse_context_to_parent():
    from research.nra_event.stateful_suffix_noise_tolerant import hierarchical_suffix_denoise

    examples = [
        ((0, 1, 0), (0, 0, 0)),
        ((0, 1, 0), (0, 1, 1)),
        ((1, 1, 0), (1, 1, 1)),
        ((1, 1, 0), (1, 1, 1)),
        ((1, 1, 0), (1, 1, 1)),
        *[ ((2, 1, 0), (1, 1, 1)) for _ in range(20) ],
    ]
    cleaned = hierarchical_suffix_denoise(
        examples, context_length=2, prior_strength=20.0
    )
    # The rare (0, 1) context is pulled toward the better-supported (1) parent.
    assert cleaned[0][1][2] == 1


def test_hierarchical_suffix_backoff_validates_prior_and_symbols():
    from research.nra_event.stateful_suffix_noise_tolerant import hierarchical_suffix_denoise

    with pytest.raises(ValueError, match="finite positive"):
        hierarchical_suffix_denoise([((0,), (1,))], context_length=1, prior_strength=0)
    with pytest.raises(ValueError, match="finite positive"):
        hierarchical_suffix_denoise([((0,), (1,))], context_length=1, prior_strength=float("nan"))
    with pytest.raises(ValueError, match="symbols must be integers"):
        hierarchical_suffix_denoise([((0.5,), (1,))], context_length=1)


def test_hierarchical_backoff_leaves_unambiguous_clean_contexts_unchanged():
    from research.nra_event.stateful_suffix_noise_tolerant import hierarchical_suffix_denoise

    # Replicate each deterministic context so leave-one-out still has
    # independent local evidence after excluding the target observation.
    clean = [
        ((0, 1, 0), (0, 1, 0)),
        ((0, 1, 0), (0, 1, 0)),
        ((1, 1, 0), (1, 1, 1)),
        ((1, 1, 0), (1, 1, 1)),
    ]
    assert hierarchical_suffix_denoise(
        clean, context_length=2, prior_strength=16.0
    ) == tuple((tuple(x), tuple(y)) for x, y in clean)


def test_hierarchical_conflicting_context_excludes_target_label_from_its_own_vote():
    from research.nra_event.stateful_suffix_noise_tolerant import hierarchical_suffix_denoise

    examples = [
        ((0,), (0,)),
        ((0,), (1,)),
    ]
    cleaned = hierarchical_suffix_denoise(
        examples, context_length=0, prior_strength=1.0
    )
    # Each observation is judged using the other observation, not itself.
    assert cleaned == (
        ((0,), (1,)),
        ((0,), (0,)),
    )


def test_hierarchical_leave_one_out_singleton_falls_back_to_parent():
    from research.nra_event.stateful_suffix_noise_tolerant import hierarchical_suffix_denoise

    examples = [
        ((0, 1), (0, 0)),
        ((1,), (1,)),
    ]
    cleaned = hierarchical_suffix_denoise(
        examples, context_length=1, prior_strength=1.0
    )
    # The sole long-context label is excluded; the shorter suffix supplies 1.
    assert cleaned[0][1][1] == 1


def test_g6_confirmatory_selection_uses_all_six_retention_lower_bounds():
    from research.nra_event.benchmark_g6_hierarchical_confirmatory import select_configuration
    from research.nra_event.benchmark_g6_hierarchical_denoising_sweep import CONFIGURATIONS

    def row(config, bounds):
        summary = {
            rate: {"retention_95_ci": [bounds[index], bounds[index] + 0.1]}
            for index, rate in enumerate(("0.01", "0.05", "0.1"))
        }
        return {
            "configuration": config,
            "clean_advantage": {"mean": 0.25},
            "matched_budget": summary,
            "unmatched_budget": summary,
        }

    tuning = {
        "results": [
            row(CONFIGURATIONS[0], [0.40, 0.60, 0.50]),
            row(CONFIGURATIONS[1], [0.45, 0.45, 0.45]),
        ]
    }
    selected, score = select_configuration(tuning)
    assert selected == CONFIGURATIONS[1]
    assert score == pytest.approx(0.45)


def test_g6_confirmatory_selection_rejects_missing_or_incomplete_intervals():
    from research.nra_event.benchmark_g6_hierarchical_confirmatory import select_configuration
    from research.nra_event.benchmark_g6_hierarchical_denoising_sweep import CONFIGURATIONS

    with pytest.raises(ValueError, match="no configuration"):
        select_configuration({
            "results": [{
                "configuration": CONFIGURATIONS[0],
                "matched_budget": {},
                "unmatched_budget": {},
            }]
        })


def test_g6_confirmatory_selection_rejects_nonpositive_clean_advantage():
    from research.nra_event.benchmark_g6_hierarchical_confirmatory import select_configuration
    from research.nra_event.benchmark_g6_hierarchical_denoising_sweep import CONFIGURATIONS

    summary = {
        rate: {"retention_95_ci": [0.85, 0.95]}
        for rate in ("0.01", "0.05", "0.1")
    }
    with pytest.raises(ValueError, match="no configuration"):
        select_configuration({
            "results": [{
                "configuration": CONFIGURATIONS[0],
                "clean_advantage": {"mean": -0.01},
                "matched_budget": summary,
                "unmatched_budget": summary,
            }]
        })
