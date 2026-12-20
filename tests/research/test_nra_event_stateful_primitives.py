from research.nra_event.stateful_primitives import discover_stateful_primitive


def _cycle_three(events):
    state = 0
    outputs = []
    for event in events:
        state = (state + event + 1) % 3
        outputs.append(1 if state == 0 else 0)
    return outputs


def test_discovers_hidden_three_state_event_machine():
    from itertools import product

    traces = [
        (events, _cycle_three(events))
        for events in product((0, 1), repeat=5)
    ]
    machine = discover_stateful_primitive(traces)
    assert machine is not None
    assert machine.state_count == 3
    for events in ((0, 1, 0, 1, 1), (1, 1, 1, 0), (0, 0, 0, 0, 0)):
        assert machine.apply(events) == tuple(_cycle_three(events))


def test_generalizes_to_longer_held_out_sequences():
    from itertools import product

    traces = [
        (events, _cycle_three(events))
        for events in product((0, 1), repeat=4)
    ]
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


def test_rejects_malformed_trace_containers_and_non_integer_symbols():
    for examples in (None, 7, "trace", b"trace", [None], [((0,),)], [((0,), (0, 1))]):
        assert discover_stateful_primitive(examples) is None
    for events, outputs in (((True,), (0,)), ((0.0,), (0,)), ((0,), (False,)), ((0,), (1.0,))):
        assert discover_stateful_primitive([(events, outputs)]) is None


def test_apply_returns_none_for_malformed_event_sequences():
    machine = discover_stateful_primitive([((0,), (1,))])
    assert machine is not None
    for events in (None, 7, "0", b"\\x00", (True,), (0.0,)):
        assert machine.apply(events) is None


def _four_state_machine(events):
    state = 0
    outputs = []
    for event in events:
        state = (state + event + 1) % 4
        outputs.append(state)
    return outputs


def test_stateful_discovery_is_trace_order_invariant_on_four_state_machine():
    from itertools import product

    traces = [
        (events, _four_state_machine(events))
        for events in product((0, 1), repeat=6)
    ]
    forward = discover_stateful_primitive(traces)
    reverse = discover_stateful_primitive(list(reversed(traces)))

    assert forward is not None
    assert reverse is not None
    assert forward.state_count == 4
    assert reverse.state_count == 4
    held_out = list(product((0, 1), repeat=9))
    for events in held_out:
        expected = tuple(_four_state_machine(events))
        assert forward.apply(events) == expected
        assert reverse.apply(events) == expected


def test_stateful_discovery_handles_trace_order_with_empty_episodes():
    from itertools import product

    traces = [
        (events, _cycle_three(events))
        for events in product((0, 1), repeat=5)
    ]
    traces.extend([((), ()), ((), ())])
    for ordered in (traces, list(reversed(traces))):
        machine = discover_stateful_primitive(ordered)
        assert machine is not None
        assert machine.state_count == 3
        assert machine.apply((1, 0, 1, 1, 0, 0, 1)) == tuple(
            _cycle_three((1, 0, 1, 1, 0, 0, 1))
        )
