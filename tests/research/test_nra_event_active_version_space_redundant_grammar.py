from research.nra_event.active_version_space import synthesize_by_version_space_queries
from research.nra_event.program_induction import OPERATORS


def test_injected_redundant_operator_aliases_are_kept_in_same_behavior_class():
    library = {**OPERATORS, "reverse_alias": OPERATORS["reverse"]}
    examples = [([1, 2, 3], [3, 2, 1])]
    queries = [[2, 3, 1], [4, 1, 3]]
    probes = [[3, 1, 2], [5, 2, 4]]

    result = synthesize_by_version_space_queries(
        examples,
        queries,
        lambda values: tuple(reversed(values)),
        max_depth=1,
        strategy="behavior_uniform",
        signature_inputs=probes,
        operator_library=library,
    )

    assert result.initial_candidates == 2
    assert result.remaining_candidates == 2
    assert result.program in {("reverse",), ("reverse_alias",)}
    assert result.signature_evaluations == 4
    assert "reverse_alias" not in OPERATORS


def test_injected_library_controls_mdl_code_width():
    library = {**OPERATORS, "reverse_alias": OPERATORS["reverse"]}
    examples = [([1, 2, 3], [3, 2, 1])]
    result = synthesize_by_version_space_queries(
        examples,
        [[2, 3, 1]],
        lambda values: tuple(reversed(values)),
        max_depth=1,
        strategy="mdl_behavior",
        signature_inputs=[[3, 1, 2]],
        operator_library=library,
    )
    assert result.initial_candidates == 2
    assert result.signature_evaluations == 2


def test_finite_signature_collision_is_resolved_by_independent_query():
    library = {
        "reverse": OPERATORS["reverse"],
        "rotate_left": OPERATORS["rotate_left"],
    }
    examples = [([1, 2], [2, 1])]
    probes = [[4, 5]]
    heldout_discriminator = [3, 1, 2]

    result = synthesize_by_version_space_queries(
        examples,
        [heldout_discriminator],
        lambda values: tuple(reversed(values)),
        max_depth=1,
        strategy="behavior_uniform",
        signature_inputs=probes,
        operator_library=library,
    )

    assert result.initial_candidates == 2
    assert result.oracle_queries == 1
    assert result.remaining_candidates == 1
    assert result.program == ("reverse",)
    assert result.resolved_on_query_pool
