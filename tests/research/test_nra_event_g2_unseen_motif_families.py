from research.nra_event.benchmark_g2_unseen_motif_families import (
    ALL_MOTIFS, HELDOUT_MOTIFS, TRAIN_MOTIFS, HELDOUT_PROGRAMS, TRAIN_PROGRAMS,
)


def test_strict_holdout_has_no_ordered_pair_motif_overlap():
    assert len(ALL_MOTIFS) == 72
    assert len(TRAIN_MOTIFS) == 48
    assert len(HELDOUT_MOTIFS) == 24
    assert set(TRAIN_MOTIFS).isdisjoint(HELDOUT_MOTIFS)
    assert len(TRAIN_PROGRAMS) == 48 * 9
    assert len(HELDOUT_PROGRAMS) == 24 * 9
    assert set(TRAIN_PROGRAMS).isdisjoint(HELDOUT_PROGRAMS)


def test_strict_holdout_has_more_than_two_hundred_unseen_compositions():
    assert len(HELDOUT_PROGRAMS) == 216
    assert len(set(HELDOUT_PROGRAMS)) == 216
