from research.nra_event.program_library import compress_program, expand_program, learn_library


def test_discovers_repeated_subprogram_and_preserves_exact_execution():
    programs = [
        ("reverse", "add_one", "negate", "sort"),
        ("reverse", "add_one", "negate", "unique"),
        ("reverse", "add_one", "negate", "keep_even"),
        ("sort", "unique"),
    ]
    result = learn_library(programs, min_frequency=3, max_primitive_length=3)
    assert result.library == {"learned_1": ("reverse", "add_one", "negate")}
    assert result.compressed_programs[:3] == (
        ("learned_1", "sort"),
        ("learned_1", "unique"),
        ("learned_1", "keep_even"),
    )
    for original, compressed in zip(programs, result.compressed_programs):
        assert expand_program(compressed, result.library) == original
    assert result.token_savings > 0


def test_does_not_create_unprofitable_or_rare_primitives():
    result = learn_library(
        [("reverse", "sort"), ("sort", "reverse")],
        min_frequency=2,
        max_primitive_length=2,
    )
    assert result.library == {}
    assert result.compressed_programs == (
        ("reverse", "sort"),
        ("sort", "reverse"),
    )


def test_library_expansion_detects_cycles():
    import pytest

    with pytest.raises(ValueError, match="cyclic"):
        expand_program(("a",), {"a": ("b",), "b": ("a",)})


def test_validation():
    import pytest

    with pytest.raises(ValueError):
        learn_library([], min_frequency=1)
    with pytest.raises(ValueError):
        learn_library([], max_primitive_length=1)



def test_learned_library_compresses_held_out_programs_without_changing_meaning():
    training = [
        ("reverse", "add_one", "negate", "sort"),
        ("reverse", "add_one", "negate", "unique"),
        ("reverse", "add_one", "negate", "keep_even"),
    ]
    result = learn_library(training, min_frequency=3, max_primitive_length=3)
    held_out = ("reverse", "add_one", "negate", "keep_odd")
    encoded = compress_program(held_out, result.library)
    assert encoded == ("learned_1", "keep_odd")
    assert expand_program(encoded, result.library) == held_out



def test_overlapping_windows_do_not_fake_repeated_occurrences():
    result = learn_library(
        [("x", "x", "x")],
        min_frequency=2,
        max_primitive_length=2,
    )
    assert result.library == {}
