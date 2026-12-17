from itertools import product

from research.nra_event.stateful_edsm import discover_edsm_mealy


def _oracle(events):
    state = 0
    outputs = []
    for event in events:
        state = (state + event + 1) % 3
        outputs.append(1 if state == 0 else 0)
    return tuple(outputs)


def test_edsm_mealy_learns_three_state_machine():
    examples = [
        (events, _oracle(events))
        for events in product((0, 1), repeat=5)
    ]
    model = discover_edsm_mealy(examples)
    assert model is not None
    assert model.state_count == 3
    for events in ((0, 1, 0, 1, 1), (1, 1, 1, 0), (0, 0, 0, 0, 0)):
        assert model.apply(events) == _oracle(events)


def test_edsm_mealy_rejects_conflicts_and_malformed_traces():
    assert discover_edsm_mealy([]) is None
    assert discover_edsm_mealy([((0,), (0,)), ((0,), (1,))]) is None
    assert discover_edsm_mealy([((0, 1), (0,))]) is None


def test_edsm_mealy_does_not_invent_unobserved_transitions():
    model = discover_edsm_mealy([((0,), (1,))])
    assert model is not None
    assert model.apply((1,)) is None


def test_edsm_mealy_preserves_all_training_traces():
    examples = [
        (events, _oracle(events))
        for events in product((0, 1), repeat=4)
    ]
    model = discover_edsm_mealy(examples)
    assert model is not None
    assert all(model.apply(events) == outputs for events, outputs in examples)



def test_edsm_compatibility_closure_rechecks_combined_rows():
    from research.nra_event.stateful_edsm import _MergeState

    # Merging 0/1 forces 2/4 and 3/5. Those merged rows then become
    # successors of another forced merge, which exposes a further conflict.
    rows = [
        {0: (0, 2), 1: (0, 3)},
        {0: (0, 4), 1: (0, 5)},
        {7: (0, 6)},
        {8: (0, 6)},
        {7: (0, 7)},
        {8: (0, 8)},
        {9: (0, 9)},
        {9: (1, 10)},
        {},
        {},
        {},
    ]
    partition = _MergeState(rows)
    assert partition.evidence(0, 1) is None
