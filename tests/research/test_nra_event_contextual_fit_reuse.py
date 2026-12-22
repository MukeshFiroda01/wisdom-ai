import numpy as np

from research.nra_event.benchmark_contextual_fit_reuse import profile_pair


def test_reused_global_fit_matches_legacy_results_and_removes_one_fit_pass():
    rng = np.random.default_rng(20261222)
    x = rng.normal(size=(180, 6))
    y = np.where(
        x[:, 0] <= 0,
        1.2 + 2.0 * x[:, 1] - 0.5 * x[:, 3],
        -0.7 - 1.5 * x[:, 2] + 0.8 * x[:, 4],
    ) + rng.normal(scale=0.04, size=180)
    examples = [(row, (float(target),)) for row, target in zip(x, y)]

    measured = profile_pair(examples)

    assert measured["same_candidate"]
    assert measured["same_reason"]
    assert measured["same_global_model_for_candidate"] is True
    assert measured["fit_attempts_saved"] == 22
    assert measured["optimized_fit_attempts"] < measured["legacy_fit_attempts"]


def test_abstaining_task_does_not_claim_a_saved_caller_side_global_fit():
    from research.nra_event.benchmark_contextual_fit_reuse import profile_pair

    rng = np.random.default_rng(20261223)
    x = rng.normal(size=(180, 6))
    y = 1.5 + 0.7 * x[:, 2] - 0.3 * x[:, 4] + rng.normal(scale=0.04, size=180)
    examples = [(row, (float(target),)) for row, target in zip(x, y)]

    measured = profile_pair(examples)

    assert not measured["candidate_found"]
    assert measured["same_candidate"]
    assert measured["same_reason"]
    assert measured["same_global_model_for_candidate"] is None
    assert measured["fit_attempts_saved"] == 0
    assert measured["optimized_fit_attempts"] == measured["legacy_fit_attempts"]
