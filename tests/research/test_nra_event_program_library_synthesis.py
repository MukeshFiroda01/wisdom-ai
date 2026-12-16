from research.nra_event.program_induction import execute, synthesize
from research.nra_event.program_library_synthesis import synthesize_with_library


def test_learned_primitive_reduces_required_search_depth():
    library = {"learned_reverse_add_negate": ("reverse", "add_one", "negate")}
    hidden = ("reverse", "add_one", "negate", "sort")
    inputs = ([1, 2, 3], [0, -2, 5], [4, 4, -1])
    examples = [(x, execute(hidden, x)) for x in inputs]

    fixed = synthesize(examples, max_depth=2)
    assert fixed.program is None
    result = synthesize_with_library(examples, library, max_depth=2)
    assert result.programs_examined < fixed.programs_examined
    assert result.program is not None
    assert "learned_reverse_add_negate" in result.program
    assert len(result.program) == 2
    assert result.expanded_operator_count == 4
    assert all(result.apply(x, library) == tuple(y) for x, y in examples)


def test_library_synthesizer_reports_failure_without_matching_vocabulary():
    result = synthesize_with_library(
        [([1, 2, 3], [1, 4, 9])],
        {},
        max_depth=2,
    )
    assert result.program is None
    assert result.programs_examined > 0


def test_library_synthesizer_handles_identity():
    result = synthesize_with_library([([1, 2], [1, 2])], {}, max_depth=0)
    assert result.program == ()
    assert result.expanded_operator_count == 0



def test_library_synthesizer_rejects_cyclic_or_unknown_library_definitions():
    import pytest

    with pytest.raises(ValueError, match="cyclic"):
        synthesize_with_library([([1], [1])], {"a": ("b",), "b": ("a",)})
    with pytest.raises(ValueError, match="unknown operator"):
        synthesize_with_library([([1], [1])], {"a": ("not_an_operator",)})
