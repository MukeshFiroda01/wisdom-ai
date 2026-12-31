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

    target = ("reverse", "sort", "unique")
    assert _structurally_representable(
        target, {"learned_pair": ("reverse", "sort")}, max_depth=2
    )
    assert not _structurally_representable(target, {}, max_depth=2)



def test_validation_demo_stream_is_disjoint_from_training_and_test_streams():
    from research.nra_event.benchmark_g2_unseen_motif_families import _examples
    from research.nra_event.program_induction import execute

    program = ("reverse", "sort", "unique")
    training, _ = _examples(program, 1001, 6, 8)
    validation, _ = _examples(program, 90001, 2, 0)
    _, heldout = _examples(program, 70001, 6, 8)
    training_inputs = {tuple(x) for x, _ in training}
    validation_inputs = {tuple(x) for x, _ in validation}
    heldout_inputs = {tuple(x) for x, _ in heldout}

    assert len(validation) == 2
    assert training_inputs.isdisjoint(validation_inputs)
    assert training_inputs.isdisjoint(heldout_inputs)
    assert validation_inputs.isdisjoint(heldout_inputs)
    assert all(execute(program, x) == y for x, y in validation)


def test_g2_validation_diagnostic_rejects_zero_validation_examples_before_running():
    import pytest
    from research.nra_event.benchmark_g2_unseen_motif_families import run_many

    with pytest.raises(ValueError, match="validation_examples"):
        run_many([1, 2, 3, 4, 5], validation_examples=0)

def test_run_many_aggregates_original_macro_validation_rejections(monkeypatch):
    import research.nra_event.benchmark_g2_unseen_motif_families as benchmark

    def fake_run_seed(seed, *args, **kwargs):
        return {
            "baseline": {"exact_rate": 1.0},
            "shared_library_macro_only": {
                "exact_rate": 0.8,
                "solved": 2,
                "per_task_solved": [True, False],
            },
            "hybrid_macro_then_bfs_fallback": {"exact_rate": 0.9},
            "validation_augmented_equal_supervision": {
                "validation_rejected_original_macro_candidates": 1,
                "baseline": {"exact_rate": 1.0},
                "shared_library_macro_only": {"exact_rate": 0.8},
                "hybrid_macro_then_bfs_fallback": {"exact_rate": 0.9},
            },
            "library_structural_coverage_rate": 0.5,
            "library_structural_coverage_per_task": [True, False],
        }

    monkeypatch.setattr(benchmark, "run_seed", fake_run_seed)
    result = benchmark.run_many([1, 2, 3, 4, 5], bootstrap_replicates=1000)
    assert result["summary"]["original_macro_candidate_validation_rejection_rate"] == 0.5
