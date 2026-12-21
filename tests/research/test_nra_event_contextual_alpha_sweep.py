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
