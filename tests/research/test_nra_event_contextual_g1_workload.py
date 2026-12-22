import numpy as np

from research.nra_event.benchmark_contextual_g1_workload import profile_task


def test_workload_profile_measures_real_12d_discovery_without_changing_protocol():
    result = profile_task("true_switch", seed=20261222, train_size=60)
    protocol = result["protocol"]
    measured = result["measurement"]

    assert protocol["input_dimensions"] == 12
    assert protocol["max_features"] == 2
    assert protocol["selection_and_scoring_changed"] is False
    assert measured["support_fit_attempts"] > 0
    assert measured["elapsed_seconds"] >= 0
    assert measured["global_model_found"]
    assert sum(measured["fit_attempts_by_support_size"].values()) == measured["support_fit_attempts"]
