from research.nra_event.stateful_primitives import discover_stateful_primitive


def _cycle_three(events):
    state = 0
    outputs = []
    for event in events:
        state = (state + event + 1) % 3
        outputs.append(1 if state == 0 else 0)
    return outputs


def test_discovers_hidden_three_state_event_machine():
    traces = []
    for first in (0, 1):
        for second in (0, 1):
            for third in (0, 1):
                events = (first, second, third)
                traces.append((events, _cycle_three(events)))
    machine = discover_stateful_primitive(traces)
    assert machine is not None
    assert machine.state_count == 3
    for events in ((0, 1, 0, 1, 1), (1, 1, 1, 0), (0, 0, 0, 0, 0)):
        assert machine.apply(events) == tuple(_cycle_three(events))


def test_generalizes_to_longer_held_out_sequences():
    traces = []
    for events in ((0,), (1,), (0, 0), (0, 1), (1, 0), (1, 1)):
        traces.append((events, _cycle_three(events)))
    machine = discover_stateful_primitive(traces)
    assert machine is not None
    held_out = (1, 0, 1, 1, 0, 0, 1, 0)
    assert machine.apply(held_out) == tuple(_cycle_three(held_out))


def test_rejects_conflicting_observations_and_bad_trace_lengths():
    assert discover_stateful_primitive([((0,), (0,)), ((0,), (1,))]) is None
    assert discover_stateful_primitive([((0, 1), (0,))]) is None
    assert discover_stateful_primitive([]) is None


def test_unknown_transition_is_not_guessed():
    machine = discover_stateful_primitive([((0,), (1,))])
    assert machine is not None
    assert machine.apply((1,)) is None
