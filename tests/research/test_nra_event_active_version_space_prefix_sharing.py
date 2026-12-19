from research.nra_event.active_version_space import (
    _enumerate_version_space,
    _enumerate_version_space_prefix_shared,
)


def test_prefix_shared_enumerator_matches_reference_candidates_and_order():
    library = {
        "add_one": lambda values: tuple(x + 1 for x in values),
        "double": lambda values: tuple(x * 2 for x in values),
        "reverse": lambda values: tuple(reversed(values)),
    }
    examples = (
        ((1, 2), (4, 6)),
        ((3, 4), (8, 10)),
    )

    reference, reference_examined, reference_checks = _enumerate_version_space(
        examples, 3, library
    )
    shared, shared_examined, shared_checks, applications = (
        _enumerate_version_space_prefix_shared(examples, 3, library)
    )

    assert shared == reference
    assert shared_examined == reference_examined
    assert shared_checks == reference_checks
    assert applications > 0


def test_prefix_that_misses_target_is_not_pruned():
    library = {
        "add_one": lambda values: tuple(x + 1 for x in values),
        "double": lambda values: tuple(x * 2 for x in values),
    }
    examples = (((1,), (4,)),)

    candidates, _, _, _ = _enumerate_version_space_prefix_shared(
        examples, 2, library
    )

    # add_one alone produces 2, but add_one -> double produces the target 4.
    assert ("add_one",) not in candidates
    assert ("add_one", "double") in candidates


def test_prefix_shared_identity_candidate_and_zero_depth():
    examples = (((1, 2), (1, 2)),)
    candidates, examined, checks, applications = (
        _enumerate_version_space_prefix_shared(examples, 0, {"identity": lambda x: x})
    )
    assert candidates == [()]
    assert examined == checks == applications == 0



def test_prefix_shared_integer_ids_preserve_negative_and_arbitrary_precision_states():
    huge = 10**100
    library = {
        "shift": lambda values: tuple(x - 7 for x in values),
        "scale": lambda values: tuple(x * huge for x in values),
    }
    examples = (
        ((-huge, 2), (-huge - 7, 2 - 7)),
        ((huge, -3), (huge - 7, -10)),
    )

    reference, reference_examined, reference_checks = _enumerate_version_space(
        examples, 2, library
    )
    shared, shared_examined, shared_checks, _ = _enumerate_version_space_prefix_shared(
        examples, 2, library
    )

    assert shared == reference
    assert shared_examined == reference_examined
    assert shared_checks == reference_checks



def test_bounded_prefix_cache_preserves_exact_candidate_set():
    library = {
        "add_one": lambda values: tuple(x + 1 for x in values),
        "double": lambda values: tuple(x * 2 for x in values),
        "reverse": lambda values: tuple(reversed(values)),
    }
    examples = (
        ((1, 2), (4, 6)),
        ((3, 4), (8, 10)),
    )
    reference, examined, checks = _enumerate_version_space(examples, 3, library)
    _, _, _, unlimited_applications = _enumerate_version_space_prefix_shared(
        examples, 3, library
    )

    for cache_limit in (0, 1, 4, 16):
        bounded, bounded_examined, bounded_checks, applications = (
            _enumerate_version_space_prefix_shared(
                examples, 3, library, max_cache_entries=cache_limit
            )
        )
        assert bounded == reference
        assert bounded_examined == examined
        assert bounded_checks == checks
        assert applications >= unlimited_applications


def test_negative_cache_limit_is_rejected():
    import pytest

    with pytest.raises(ValueError, match="max_cache_entries"):
        _enumerate_version_space_prefix_shared(
            (((1,), (2,)),), 1, {"add_one": lambda x: (x[0] + 1,)},
            max_cache_entries=-1,
        )


def test_bounded_prefix_cache_preserves_integer_key_path():
    library = {
        "add_one": lambda values: tuple(x + 1 for x in values),
        "double": lambda values: tuple(x * 2 for x in values),
        "reverse": lambda values: tuple(reversed(values)),
    }
    examples = (
        ((1, 2), (4, 6)),
        ((3, 4), (8, 10)),
    )
    reference, examined, checks = _enumerate_version_space(examples, 5, library)
    _, _, _, unlimited_applications = _enumerate_version_space_prefix_shared(
        examples, 5, library
    )

    for cache_limit in (0, 1, 4, 16):
        bounded, bounded_examined, bounded_checks, applications = (
            _enumerate_version_space_prefix_shared(
                examples, 5, library, max_cache_entries=cache_limit
            )
        )
        assert bounded == reference
        assert bounded_examined == examined
        assert bounded_checks == checks
        assert applications >= unlimited_applications
