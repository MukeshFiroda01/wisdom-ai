import numpy as np

from research.nra_event.contextual_sparse_affine import (
    discover_contextual_sparse_affine_map,
    discover_contextual_sparse_affine_map_with_reason,
    _discover_contextual_sparse_affine_map_with_global_model,
)


def _make_examples(seed=17, noise=0.01, count=500):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(count, 5))
    y = np.where(
        x[:, 0] <= 0,
        1.2 + 2.0 * x[:, 1] - 0.5 * x[:, 3],
        -0.7 - 1.5 * x[:, 2] + 0.8 * x[:, 4],
    )
    y += rng.normal(scale=noise, size=count)
    return [(row, (target,)) for row, target in zip(x, y)]


def test_discovers_context_gated_sparse_affine_regimes():
    model = discover_contextual_sparse_affine_map(
        _make_examples(), max_features=2, minimum_improvement_bic=6.0
    )
    assert model is not None
    assert model.context_feature == 0
    for context in (-2.0, -0.2, 0.2, 2.0):
        x = np.array([context, 0.4, -0.3, 1.2, 0.7])
        expected = (
            1.2 + 2.0*x[1] - 0.5*x[3]
            if context <= model.threshold
            else -0.7 - 1.5*x[2] + 0.8*x[4]
        )
        assert abs(model.apply(x)[0] - expected) < 0.03
    assert model.parameter_count <= 12


def test_rejects_single_global_affine_mechanism():
    rng = np.random.default_rng(5)
    x = rng.normal(size=(400, 5))
    y = 2.0 + 0.4*x[:, 1] - 1.1*x[:, 3] + rng.normal(scale=0.02, size=len(x))
    examples = [(row, (target,)) for row, target in zip(x, y)]
    assert discover_contextual_sparse_affine_map(examples, max_features=2) is None


def test_rejects_malformed_examples():
    assert discover_contextual_sparse_affine_map([((1.0, 2.0), (1.0,)), ((1.0,), (2.0,))]) is None



def test_diagnostic_api_reports_acceptance_without_changing_map():
    examples = _make_examples()
    original = discover_contextual_sparse_affine_map(examples, max_features=2)
    diagnostic, reason = discover_contextual_sparse_affine_map_with_reason(
        examples, max_features=2
    )
    assert reason == "accepted"
    assert diagnostic == original


def test_diagnostic_api_distinguishes_insufficient_contextual_bic_gain():
    rng = np.random.default_rng(5)
    x = rng.normal(size=(400, 5))
    y = 2.0 + 0.4*x[:, 1] - 1.1*x[:, 3] + rng.normal(scale=0.02, size=len(x))
    examples = [(row, (target,)) for row, target in zip(x, y)]
    model, reason = discover_contextual_sparse_affine_map_with_reason(examples)
    assert model is None
    assert reason == "insufficient_bic_improvement"


def test_diagnostic_api_distinguishes_invalid_and_undersized_partitions():
    examples = _make_examples()
    model, reason = discover_contextual_sparse_affine_map_with_reason(
        examples, min_region_samples=1
    )
    assert model is None
    assert reason == "invalid_min_region_samples"

    model, reason = discover_contextual_sparse_affine_map_with_reason(
        examples, min_region_samples=1000
    )
    assert model is None
    assert reason == "no_eligible_partition"


def test_diagnostic_api_rejects_non_finite_thresholds():
    examples = _make_examples()
    for threshold in (float("nan"), float("inf"), float("-inf"), None, 10**10000):
        model, reason = discover_contextual_sparse_affine_map_with_reason(
            examples, ambiguity_delta_bic=threshold
        )
        assert model is None
        assert reason == "invalid_input"

        model, reason = discover_contextual_sparse_affine_map_with_reason(
            examples, minimum_improvement_bic=threshold
        )
        assert model is None
        assert reason == "invalid_input"


def test_split_threshold_avoids_overflow_for_large_finite_values():
    from research.nra_event.contextual_sparse_affine import _split_threshold

    threshold = _split_threshold(1.0e308, 1.1e308)
    assert np.isfinite(threshold)
    assert 1.0e308 <= threshold < 1.1e308

    threshold = _split_threshold(-1.0e308, 1.0e308)
    assert threshold == 0.0


def test_split_threshold_handles_adjacent_representable_values():
    from research.nra_event.contextual_sparse_affine import _split_threshold

    left = 1.0
    right = np.nextafter(left, np.inf)
    threshold = _split_threshold(left, right)
    assert threshold == left
    assert (left <= threshold) != (right <= threshold)


def test_sparse_affine_fit_abstains_when_residual_sum_squares_overflows():
    from research.nra_event.noisy_sparse_affine_discovery import _fit_support

    x = np.arange(4.0).reshape(-1, 1)
    y = np.array([1.0e200, -1.0e200, 1.0e200, -1.0e200])
    assert _fit_support(x, y, ()) is None



def test_split_threshold_preserves_partitions_for_negative_and_subnormal_values():
    from research.nra_event.contextual_sparse_affine import _split_threshold

    smallest = np.nextafter(0.0, np.inf)
    pairs = (
        (-1.1e308, -1.0e308),
        (-smallest, 0.0),
        (0.0, smallest),
        (-0.0, smallest),
    )
    for left, right in pairs:
        threshold = _split_threshold(left, right)
        assert np.isfinite(threshold)
        assert left <= threshold < right
        assert left <= threshold
        assert not right <= threshold



def test_internal_diagnostic_reuses_global_fit_and_preserves_public_result():
    examples = _make_examples()
    candidate, reason, global_model = _discover_contextual_sparse_affine_map_with_global_model(
        examples, max_features=2
    )
    public_candidate, public_reason = discover_contextual_sparse_affine_map_with_reason(
        examples, max_features=2
    )
    assert reason == public_reason == "accepted"
    assert candidate == public_candidate
    assert global_model is not None
    assert global_model.input_dimensions == 5


def test_internal_diagnostic_returns_global_fit_on_late_abstention():
    examples = _make_examples()
    candidate, reason, global_model = _discover_contextual_sparse_affine_map_with_global_model(
        examples, min_region_samples=1000
    )
    assert candidate is None
    assert reason == "no_eligible_partition"
    assert global_model is not None


def test_contextual_discovery_rejects_invalid_search_controls_and_malformed_rows():
    examples = _make_examples()
    for max_features in (-1, 2.5, True, "2"):
        model, reason = discover_contextual_sparse_affine_map_with_reason(
            examples, max_features=max_features
        )
        assert model is None
        assert reason == "invalid_input"

    for minimum in (0, -1, 2.5, True):
        model, reason = discover_contextual_sparse_affine_map_with_reason(
            examples, min_region_samples=minimum
        )
        assert model is None
        assert reason == "invalid_input"

    for malformed in ([((),)], [(1.0,)], [None]):
        model, reason = discover_contextual_sparse_affine_map_with_reason(malformed)
        assert model is None
        assert reason == "invalid_input"


def test_contextual_discovery_rejects_boolean_bic_thresholds():
    examples = _make_examples()
    for keyword in ("ambiguity_delta_bic", "minimum_improvement_bic"):
        model, reason = discover_contextual_sparse_affine_map_with_reason(
            examples, **{keyword: True}
        )
        assert model is None
        assert reason == "invalid_input"


def test_separate_region_variance_penalty_is_opt_in_and_default_is_unchanged():
    examples = _make_examples()
    default = _discover_contextual_sparse_affine_map_with_global_model(examples)
    explicit_default = _discover_contextual_sparse_affine_map_with_global_model(
        examples, separate_region_variance_penalty=False
    )
    assert default == explicit_default

    candidate, reason, global_model = _discover_contextual_sparse_affine_map_with_global_model(
        examples, separate_region_variance_penalty="yes"
    )
    assert candidate is None
    assert reason == "invalid_input"
    assert global_model is None
