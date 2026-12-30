from research.nra_event.benchmark_g2_unseen_compositions import (
    HELDOUT_PROGRAMS, MOTIFS, OP_NAMES, TRAIN_PROGRAMS, run_seed,
)


def test_g2_covers_every_ordered_nonidentical_two_operator_motif():
    expected = {
        (left, right)
        for left in OP_NAMES
        for right in OP_NAMES
        if left != right
    }
    assert len(MOTIFS) == len(expected) == 72
    assert set(MOTIFS) == expected


def test_g2_has_432_unique_heldout_compositions_disjoint_from_training():
    assert len(TRAIN_PROGRAMS) == 72 * 3
    assert len(HELDOUT_PROGRAMS) == 72 * 6
    assert len(set(HELDOUT_PROGRAMS)) == 432
    assert set(TRAIN_PROGRAMS).isdisjoint(HELDOUT_PROGRAMS)
    for motif in MOTIFS:
        training_tails = {program[2] for program in TRAIN_PROGRAMS if program[:2] == motif}
        heldout_tails = {program[2] for program in HELDOUT_PROGRAMS if program[:2] == motif}
        assert len(training_tails) == 3
        assert len(heldout_tails) == 6
        assert training_tails.isdisjoint(heldout_tails)


def test_g2_one_seed_reports_baseline_and_library_against_same_heldout_programs():
    result = run_seed(20261217, train_examples=6, heldout_examples=4)
    assert result["heldout_unique_programs"] == 432
    assert result["candidate_selector"] == "phrase_support"
    assert result["baseline"]["exact_heldout"] <= 432
    assert result["shared_library"]["exact_heldout"] <= 432
    assert len(result["baseline"]["per_task_exact"]) == 432
    assert len(result["shared_library"]["per_task_exact"]) == 432
    audit = result["generator_audit"]
    assert audit["intended_motif_count"] == 72
    assert 0.0 <= audit["motif_recall"] <= 1.0
    assert 0.0 <= audit["library_macro_precision"] <= 1.0
    assert result["candidate_count_mean"] >= 1.0


def test_g2_generator_audit_expands_nested_macros_and_counts_every_definition():
    from research.nra_event.benchmark_g2_unseen_compositions import _audit_library

    left, right = MOTIFS[0]
    library = {
        "learned_1": (left, right),
        "learned_2": ("learned_1", OP_NAMES[0]),
        "learned_3": (left, right),
    }
    audit = _audit_library(library)
    assert audit["exact_motifs_recovered"] == 1
    assert audit["motif_recall"] == 1.0 / 72
    assert audit["library_macro_precision"] == 2.0 / 3.0
    assert audit["unintended_macro_bodies"] == [
        {"symbol": "learned_2", "expanded_body": [left, right, OP_NAMES[0]]}
    ]



def test_g2_flat_macro_induction_never_builds_macros_from_macro_symbols():
    from research.nra_event.program_library import learn_library

    programs = [
        ("add_one", "keep_even", "reverse"),
        ("add_one", "keep_even", "sort"),
        ("add_one", "keep_even", "unique"),
        ("negate", "reverse", "sort"),
        ("negate", "reverse", "unique"),
        ("negate", "reverse", "rotate_left"),
    ]
    learned = learn_library(
        programs,
        min_frequency=2,
        max_primitive_length=2,
        max_primitives=8,
        allow_nested_primitives=False,
    )
    assert learned.library
    assert all(
        not any(token in learned.library for token in body)
        for body in learned.library.values()
    )
