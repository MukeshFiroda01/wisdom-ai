from research.nra_event.benchmark_contextual_alpha_sweep import run


def test_contextual_alpha_sweep_smoke_and_monotonicity():
    result = run(tasks_per_family=4, seeds=1, train_size=100, validation_size=120, alphas=(0.05, 0.01, 0.001))
    assert result['alphas_predeclared'] == [0.05, 0.01, 0.001]
    assert {row['family'] for row in result['results']} == {'true_switch', 'variance_only'}
    for family in result['results']:
        counts = [row['accepted'] for row in family['alpha_results']]
        assert counts == sorted(counts, reverse=True)
        assert family['candidate_proposed'] + family['discovery_abstained'] == 4
        assert family['p_values_tested'] + family['p_value_unavailable'] == family['candidate_proposed']
        for row in family['alpha_results']:
            assert 'true_switch_detection_rate' not in row
            assert 0.0 <= row['verification_acceptance_rate_among_proposed'] <= 1.0
            assert row['accepted'] <= row['p_values_tested']
            assert row['accepted'] <= row['candidate_proposed']
            if row['p_values_tested']:
                assert 0.0 <= row['acceptance_rate_among_tested'] <= 1.0
            if family['family'] == 'true_switch':
                assert row['verification_acceptance_rate_given_correct_context_feature_0'] is None or (
                    0.0 <= row['verification_acceptance_rate_given_correct_context_feature_0'] <= 1.0
                )


def test_seed_cluster_bootstrap_is_deterministic_and_uses_whole_seed_denominators():
    from research.nra_event.benchmark_contextual_alpha_sweep import (
        _seed_cluster_bootstrap_ratio_ci,
    )

    rows = [
        {
            "candidate_proposed": 10,
            "p_values_recorded": 8,
            "alpha_results": [{"accepted": 2}],
        },
        {
            "candidate_proposed": 100,
            "p_values_recorded": 80,
            "alpha_results": [{"accepted": 20}],
        },
        {
            "candidate_proposed": 5,
            "p_values_recorded": 4,
            "alpha_results": [{"accepted": 1}],
        },
    ]
    first = _seed_cluster_bootstrap_ratio_ci(rows, 0, "candidate_proposed")
    second = _seed_cluster_bootstrap_ratio_ci(rows, 0, "candidate_proposed")
    assert first == second
    assert first is not None and 0.0 <= first[0] <= first[1] <= 1.0
    tested = _seed_cluster_bootstrap_ratio_ci(rows, 0, "p_values_recorded")
    assert tested is not None and 0.0 <= tested[0] <= tested[1] <= 1.0


def test_alpha_sweep_reports_seed_cluster_intervals_separately_from_wilson():
    result = run(
        tasks_per_family=3,
        seeds=3,
        train_size=100,
        validation_size=120,
        alphas=(0.05, 0.01),
    )
    for family in result["results"]:
        for row in family["alpha_results"]:
            for key in (
                "seed_cluster_bootstrap_95_among_proposed",
                "seed_cluster_bootstrap_95_among_tested",
            ):
                interval = row[key]
                assert interval is None or (
                    len(interval) == 2 and 0.0 <= interval[0] <= interval[1] <= 1.0
                )
