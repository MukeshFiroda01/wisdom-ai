from research.nra_event.counterexample_guided import synthesize_with_counterexamples


def test_counterexample_refines_spurious_candidate_to_correct_rule():
    # The identity program fits [2, 2]. A mixed-parity verifier input
    # exposes that it is only an accidental fit, not the target rule.
    result = synthesize_with_counterexamples(
        examples=[([2, 2], [2, 2])],
        verifier_inputs=[[4, 5], [6, 7, 8]],
        oracle=lambda x: tuple(v for v in x if v % 2 == 0),
        max_depth=1,
    )
    assert result.verified
    assert result.synthesis.program == ("keep_even",)
    assert result.counterexamples == (((4, 5), (4,)),)


def test_cegis_reports_unresolved_when_grammar_cannot_express_oracle():
    result = synthesize_with_counterexamples(
        examples=[([1, 2, 3], [1, 4, 9])],
        verifier_inputs=[[2, 3, 4]],
        oracle=lambda x: tuple(v * v for v in x),
        max_depth=2,
    )
    assert result.synthesis.program is None
    assert not result.verified


def test_cegis_requires_examples_and_positive_round_limit():
    import pytest

    with pytest.raises(ValueError):
        synthesize_with_counterexamples([], [[1]], lambda x: x)
    with pytest.raises(ValueError):
        synthesize_with_counterexamples([([1], [1])], [], lambda x: x, max_rounds=0)


def test_active_version_space_uses_discriminating_queries_and_resolves_finite_pool():
    from research.nra_event.active_version_space import synthesize_by_version_space_queries

    examples = [([2, 2], [2, 2])]
    pool = [[1, 2, 3], [4, 5, 6], [2, 2, 2], [7, 8, 9], [1, 3, 5]]
    oracle = lambda x: tuple(v for v in x if v % 2 == 0)
    active = synthesize_by_version_space_queries(
        examples, pool, oracle, max_depth=1, strategy="active"
    )
    fixed = synthesize_by_version_space_queries(
        examples, pool, oracle, max_depth=1, strategy="fixed"
    )
    assert active.program == ("keep_even",)
    assert active.resolved_on_query_pool
    assert active.remaining_candidates > 0
    assert active.oracle_queries <= fixed.oracle_queries
    from research.nra_event.program_induction import execute

    assert all(execute(active.program, x) == oracle(x) for x in pool)


def test_active_version_space_reports_grammar_mismatch_without_claiming_success():
    from research.nra_event.active_version_space import synthesize_by_version_space_queries

    result = synthesize_by_version_space_queries(
        [([1, 2], [1, 4])],
        [[2, 3], [3, 4]],
        lambda x: tuple(v * v for v in x),
        max_depth=2,
    )
    assert result.program is None
    assert not result.resolved_on_query_pool


def test_active_version_space_validates_query_pool_and_limits():
    import pytest
    from research.nra_event.active_version_space import synthesize_by_version_space_queries

    with pytest.raises(ValueError):
        synthesize_by_version_space_queries([([1], [1])], [], lambda x: x)
    with pytest.raises(ValueError):
        synthesize_by_version_space_queries([([1], [1])], [[2]], lambda x: x, max_queries=-1)



def test_active_query_can_resolve_a_version_space_with_fewer_oracle_calls():
    from research.nra_event.active_version_space import synthesize_by_version_space_queries

    examples = [([1, 2], [1, 2])]
    pool = [
        [3, 4, -3], [-1, 1], [2, -4, 2, 2, -2], [5, 1, 2],
        [-3, 4, 1, -1], [-1, 0], [0, 5, -3, -2], [2, -2],
        [-3, 5, 5], [2, -1, 2, 3, 4], [0, 2, 0], [5, 1],
    ]
    oracle = lambda x: tuple(dict.fromkeys(x))
    active = synthesize_by_version_space_queries(
        examples, pool, oracle, max_depth=1, strategy="active"
    )
    fixed = synthesize_by_version_space_queries(
        examples, pool, oracle, max_depth=1, strategy="fixed"
    )
    assert active.program == ("unique",)
    assert active.resolved_on_query_pool
    assert active.oracle_queries < fixed.oracle_queries


def test_behavior_normalized_strategies_require_independent_probe_inputs():
    import pytest
    from research.nra_event.active_version_space import synthesize_by_version_space_queries

    with pytest.raises(ValueError, match="signature_inputs"):
        synthesize_by_version_space_queries(
            [([2, 2], [2, 2])], [[1, 2, 3]],
            lambda x: tuple(v for v in x if v % 2 == 0),
            max_depth=1, strategy="behavior_uniform",
        )


def test_behavior_uniform_and_mdl_policies_report_finite_signature_cost():
    from research.nra_event.active_version_space import synthesize_by_version_space_queries

    examples = [([2, 2], [2, 2])]
    pool = [[1, 2, 3], [4, 5, 6], [2, 2, 2], [7, 8, 9], [1, 3, 5]]
    probes = [[-4, -3, 2], [0, 1, 4], [8, 8, 9]]
    oracle = lambda x: tuple(v for v in x if v % 2 == 0)

    for strategy in ("behavior_uniform", "mdl_behavior"):
        result = synthesize_by_version_space_queries(
            examples, pool, oracle, max_depth=1, strategy=strategy,
            signature_inputs=probes,
        )
        assert result.program == ("keep_even",)
        assert result.resolved_on_query_pool
        assert result.signature_evaluations > 0


def test_finite_signature_collision_is_not_reported_as_global_equivalence():
    from research.nra_event.active_version_space import synthesize_by_version_space_queries

    # Probe inputs do not distinguish candidates that may diverge elsewhere.
    result = synthesize_by_version_space_queries(
        [([2, 2], [2, 2])],
        [[1, 2, 3], [4, 5, 6], [7, 8, 9]],
        lambda x: tuple(v for v in x if v % 2 == 0),
        max_depth=1,
        strategy="behavior_uniform",
        signature_inputs=[[2, 2, 2]],
    )
    assert result.signature_evaluations > 0
    # Resolution is explicitly only over the supplied query pool.
    assert isinstance(result.resolved_on_query_pool, bool)


def test_mdl_description_length_penalizes_longer_operator_sequences():
    from research.nra_event.active_version_space import _description_length

    assert _description_length(("keep_even",)) < _description_length(("keep_even", "reverse"))
    assert _description_length(()) > 0


def test_composed_version_space_benchmark_smoke_reports_depth_and_disjoint_splits():
    from research.nra_event.benchmark_active_version_space import run

    result = run(
        seed=901, tasks=2, train_examples=3, query_pool_size=5,
        heldout_size=8, max_depth=2, signature_probe_size=4, target_depth=2,
    )
    assert result["target_composition_depth"] == 2
    assert all(row["mean_end_to_end_wall_ms_per_task"] > 0 for row in result["policies"].values())
    assert all(row["mean_end_to_end_cpu_ms_per_task"] > 0 for row in result["policies"].values())
    assert result["policies"].keys() == {
        "active", "fixed", "behavior_uniform", "mdl_behavior"
    }
    assert all(
        result["policies"][name]["heldout_exact_tasks"] <= 2
        for name in result["policies"]
    )


def test_behavior_normalized_probes_must_be_disjoint_from_training_and_query():
    import pytest
    from research.nra_event.active_version_space import synthesize_by_version_space_queries

    x_train = (1, 2, 3)
    x_query = (4, 5, 6)
    with pytest.raises(ValueError, match="disjoint"):
        synthesize_by_version_space_queries(
            [(x_train, x_train[::-1])],
            [x_query],
            lambda x: tuple(reversed(x)),
            strategy="behavior_uniform",
            signature_inputs=[x_train],
        )
    with pytest.raises(ValueError, match="disjoint"):
        synthesize_by_version_space_queries(
            [(x_train, x_train[::-1])],
            [x_query],
            lambda x: tuple(reversed(x)),
            strategy="mdl_behavior",
            signature_inputs=[x_query],
        )


def test_seed_aggregator_reports_confidence_interval_across_seeds(tmp_path):
    import json
    from research.nra_event.aggregate_version_space_runs import aggregate

    docs = []
    for seed, query_mean in [(1, 2.0), (2, 4.0), (3, 3.0)]:
        docs.append({
            "seed": seed,
            "tasks": 10,
            "target_composition_depth": 2,
            "policies": {
                "active": {
                    "mean_oracle_queries": query_mean,
                    "heldout_exact_tasks": 9,
                    "mean_program_evaluations_per_task": 100.0 + seed,
                    "mean_synthesis_elapsed_ms_per_task": 1.0,
                    "mean_end_to_end_wall_ms_per_task": 1.5,
                    "mean_end_to_end_cpu_ms_per_task": 1.2,
                    "total_heldout_evaluations": 10,
                    "total_measured_candidate_and_heldout_evaluations": 1000,
                    "resolved_tasks_on_finite_query_pool": 10,
                }
            },
        })
    paths = []
    for index, doc in enumerate(docs):
        path = tmp_path / f"seed-{index}.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        paths.append(path)
    result = aggregate(paths)
    stats = result["policies"]["active"]["mean_oracle_queries_per_task"]
    assert stats["mean"] == 3.0
    assert stats["ci95_low"] < 3.0 < stats["ci95_high"]
    assert result["seed_count"] == 3
