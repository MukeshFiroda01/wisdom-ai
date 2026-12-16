from research.nra_event.stateful_primitives import StatefulPrimitive
from research.nra_event.stateful_composition import compose_stateful_primitives


def test_composition_matches_sequential_execution_on_all_short_inputs():
    first = StatefulPrimitive(
        transitions=(
            {0: (1, 1), 1: (0, 0)},
            {0: (0, 1), 1: (1, 0)},
        ),
        initial_state=0,
        training_traces=0,
    )
    second = StatefulPrimitive(
        transitions=(
            {0: (1, 0), 1: (0, 1)},
            {0: (0, 1), 1: (1, 0)},
        ),
        initial_state=0,
        training_traces=0,
    )
    composed = compose_stateful_primitives(first, second)

    for length in range(6):
        for value in range(2**length):
            events = tuple((value >> bit) & 1 for bit in range(length))
            intermediate = first.apply(events)
            assert intermediate is not None
            expected = second.apply(intermediate)
            assert expected is not None
            assert composed.apply(events) == expected


def test_composition_preserves_undefined_transitions():
    first = StatefulPrimitive(
        transitions=({0: (7, 0)},), initial_state=0, training_traces=0
    )
    second = StatefulPrimitive(
        transitions=({1: (3, 0)},), initial_state=0, training_traces=0
    )
    composed = compose_stateful_primitives(first, second)
    assert composed.apply((0,)) is None


def test_composition_materializes_only_reachable_product_states():
    first = StatefulPrimitive(
        transitions=({0: (0, 0), 1: (1, 1)}, {0: (1, 1)}),
        initial_state=0,
        training_traces=0,
    )
    second = StatefulPrimitive(
        transitions=({0: (0, 0), 1: (1, 1)}, {0: (0, 1)}),
        initial_state=0,
        training_traces=0,
    )
    composed = compose_stateful_primitives(first, second)
    assert composed.state_count <= first.state_count * second.state_count
