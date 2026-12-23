from research.nra_event.program_induction import execute, synthesize


def test_synthesizes_composed_rule_and_generalizes_to_unseen_input():
    examples = [
        ([1, 2, 3], [4, 3, 2]),
        ([0, 5, -1], [0, 6, 1]),
        ([2, 2, 7], [8, 3, 3]),
    ]
    result = synthesize(examples, max_depth=2)
    assert result.program is not None
    assert all(execute(result.program, x) == tuple(y) for x, y in examples)
    assert result.apply([9, -2, 4]) == (5, -1, 10)


def test_synthesis_finds_shortest_program_first():
    result = synthesize([([3, 1, 2], [1, 2, 3])], max_depth=2)
    assert result.program == ("sort",)


def test_reports_failure_when_program_is_outside_grammar():
    result = synthesize([([1, 2, 3], [1, 4, 9])], max_depth=2)
    assert result.program is None
    assert result.programs_examined > 0


def test_identity_program_is_zero_search():
    result = synthesize([([1, 2], [1, 2])])
    assert result.program == ()
    assert result.programs_examined == 0


def test_distinct_programs_can_be_semantically_equivalent_on_bounded_domain():
    from itertools import product

    # add_one(add_one(x)) and add_two(x) are distinct syntax trees but
    # denote the same total function over integer tuples.
    left = ("add_one", "add_one")
    right = ("add_two",)
    assert left != right

    domain = [
        values
        for length in range(4)
        for values in product(range(-2, 3), repeat=length)
    ]
    assert all(execute(left, values) == execute(right, values) for values in domain)
