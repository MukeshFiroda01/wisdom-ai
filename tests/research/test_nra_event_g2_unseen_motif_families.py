from research.nra_event.benchmark_g2_unseen_motif_families import (
    ALL_MOTIFS,
    HELDOUT_MOTIFS,
    HELDOUT_MOTIF_CLASSES,
    HELDOUT_PROGRAMS,
    MOTIF_EQUIVALENCE_CLASSES,
    PAIR_MOTIF_CLASSES,
    TRAIN_MOTIFS,
    TRAIN_MOTIF_CLASSES,
    TRAIN_PROGRAMS,
)


def test_strict_holdout_has_no_syntactic_or_behavioral_motif_overlap():
    assert len(ALL_MOTIFS) == 72
    assert len(MOTIF_EQUIVALENCE_CLASSES) == 45
    assert len(PAIR_MOTIF_CLASSES) == 27
    assert len(TRAIN_MOTIFS) == 46
    assert len(HELDOUT_MOTIFS) == 26
    assert set(TRAIN_MOTIFS).isdisjoint(HELDOUT_MOTIFS)
    assert set(TRAIN_MOTIF_CLASSES).isdisjoint(HELDOUT_MOTIF_CLASSES)
    assert all(len(group) == 2 for group in HELDOUT_MOTIF_CLASSES)
    assert len(TRAIN_PROGRAMS) == 46 * 9
    assert len(HELDOUT_PROGRAMS) == 26 * 9
    assert set(TRAIN_PROGRAMS).isdisjoint(HELDOUT_PROGRAMS)


def test_strict_holdout_has_more_than_two_hundred_behaviorally_unseen_compositions():
    assert len(HELDOUT_PROGRAMS) == 234
    assert len(set(HELDOUT_PROGRAMS)) == 234


def test_structural_coverage_diagnostic_separates_vocabulary_from_fit():
    from research.nra_event.benchmark_g2_unseen_motif_families import (
        _structurally_representable,
    )

    target = ("reverse", "sort", "deduplicate")
    assert _structurally_representable(
        target, {"learned_pair": ("reverse", "sort")}, max_depth=2
    )
    assert not _structurally_representable(target, {}, max_depth=2)
