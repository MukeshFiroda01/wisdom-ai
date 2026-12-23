from research.nra_event.benchmark_g2_unseen_compositions import (
    HELDOUT_PROGRAMS, MOTIFS, TRAIN_PROGRAMS, run_seed,
)


def test_g2_has_204_unique_heldout_compositions_disjoint_from_training():
    assert len(MOTIFS) == 34
    assert len(HELDOUT_PROGRAMS) == 204
    assert len(set(HELDOUT_PROGRAMS)) == 204
    assert set(TRAIN_PROGRAMS).isdisjoint(HELDOUT_PROGRAMS)


def test_g2_one_seed_reports_baseline_and_library_against_same_heldout_programs():
    result = run_seed(20261217, train_examples=6, heldout_examples=4)
    assert result["heldout_unique_programs"] == 204
    assert result["baseline"]["exact_heldout"] <= 204
    assert result["shared_library"]["exact_heldout"] <= 204
    assert len(result["baseline"]["per_task_exact"]) == 204
    assert len(result["shared_library"]["per_task_exact"]) == 204
