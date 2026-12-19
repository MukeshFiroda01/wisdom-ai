from research.nra_event.benchmark_polynomial_discovery import run_benchmark


def test_polynomial_benchmark_discovers_non_affine_and_composes_unseen_inputs():
    result = run_benchmark([31, 32, 33], tasks_per_seed=5)
    assert result["positive"]["tasks"] == 15
    assert result["positive"]["success"] == 15
    assert result["composition"]["tasks"] == 15
    assert result["composition"]["success"] == 15
    assert sum(item["tasks"] for item in result["composition"]["by_depth"].values()) == 15


def test_polynomial_benchmark_rejects_out_of_class_and_corrupted_controls():
    result = run_benchmark([71, 72], tasks_per_seed=4)
    assert result["negative_controls"]["quartic_rejected"] == 8
    assert result["negative_controls"]["quartic_false_acceptances"] == 0
    assert result["negative_controls"]["corrupted_rejected"] == 8
    assert result["negative_controls"]["corrupted_false_acceptances"] == 0
    assert result["negative_controls"]["multi_noise_rejected"] == 8
    assert result["negative_controls"]["multi_noise_false_acceptances"] == 0
    assert result["negative_controls"]["adversarial_rejected"] == 8
    assert result["negative_controls"]["adversarial_false_acceptances"] == 0
    for family in ("absolute_value", "modulo", "floor_quadratic"):
        assert result["negative_controls"]["non_polynomial"][family]["rejected"] == 8
        assert result["negative_controls"]["non_polynomial"][family]["false_acceptances"] == 0


def test_polynomial_benchmark_is_seed_deterministic():
    first = run_benchmark([404], tasks_per_seed=3)
    second = run_benchmark([404], tasks_per_seed=3)
    assert first["positive"] == second["positive"]
    assert first["negative_controls"] == second["negative_controls"]
    assert first["composition"] == second["composition"]
    assert first["per_seed"] == second["per_seed"]
