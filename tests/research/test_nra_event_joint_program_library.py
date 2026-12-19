from research.nra_event.benchmark_joint_program_library import run
from research.nra_event.program_candidate_induction import (
    enumerate_matching_programs,
    select_joint_candidates,
)


def test_candidate_enumeration_keeps_all_exact_fit_programs():
    examples = [
        ([1, 2, 3], [3, 2, 1]),
        ([4, 5], [5, 4]),
    ]
    candidates, examined, _ = enumerate_matching_programs(examples, max_depth=2)
    assert ("reverse",) in candidates
    assert ("reverse", "reverse") not in candidates
    assert examined == 9 + 81


def test_joint_selection_is_deterministic_and_selects_per_task_candidates():
    sets = [
        (("reverse", "add_one"), ("sort", "negate")),
        (("reverse", "add_two"), ("sort", "unique")),
        (("reverse", "negate"), ("unique", "rotate_left")),
    ]
    first = select_joint_candidates(sets, min_task_support=3)
    second = select_joint_candidates(sets, min_task_support=3)
    assert first == second
    chosen, phrases = first
    assert len(chosen) == 3
    assert ("reverse",) not in phrases

    motif_sets = [
        (("reverse", "add_one", "negate"), ("sort", "negate")),
        (("reverse", "add_one", "sort"), ("unique", "rotate_left")),
        (("reverse", "add_one", "unique"), ("keep_even", "add_two")),
    ]
    chosen, phrases = select_joint_candidates(motif_sets, min_task_support=3)
    assert ("reverse", "add_one") in phrases
    assert all(("reverse", "add_one") in tuple(
        chosen_program[i:i + 2] for i in range(len(chosen_program) - 1)
    ) for chosen_program in chosen)


def test_joint_program_library_benchmark_is_reproducible():
    kwargs = {"seeds": (20261217, 20261218), "train_examples": 6}
    first = run(**kwargs)
    second = run(**kwargs)
    # Wall-clock measurements are expected to vary between repeated runs.
    for result in (first, second):
        for row in result["per_seed"]:
            row.pop("discovery_elapsed_ms")
    assert first == second
    assert first["summary"]["seed_count"] == 2
    assert first["summary"]["heldout_total"] == 12
    assert first["summary"]["baseline_exact_total"] >= 0
    assert first["summary"]["library_exact_total"] >= 0
    assert first["summary"]["global_library_exact_total"] >= 0
    assert first["summary"]["median_global_total_description_tokens"] >= 0
    assert first["summary"]["median_phrase_total_description_tokens"] >= 0
    assert first["summary"]["median_global_selection_candidate_evaluations"] > 0


def test_global_cost_selection_keeps_exact_fit_candidates_and_shared_primitives():
    from research.nra_event.program_candidate_induction import (
        select_candidates_by_global_compression_cost,
    )

    candidate_sets = [
        (("reverse", "add_one", "negate"), ("sort", "unique", "rotate_left")),
        (("reverse", "add_one", "sort"), ("keep_even", "add_two", "reverse")),
        (("reverse", "add_one", "unique"), ("sort", "negate", "keep_even")),
    ]
    chosen, phrases, evaluations = select_candidates_by_global_compression_cost(
        candidate_sets, max_phrase_length=2, min_task_support=3, max_sweeps=4
    )
    assert all(program in candidates for program, candidates in zip(chosen, candidate_sets))
    assert all(len(phrase) >= 2 for phrase in phrases)
    # A cost-minimizing selector may reject primitives whose definition cost
    # exceeds the compression benefit. Any retained primitive must be shared.
    for phrase in phrases:
        support = sum(
            any(program[i:i + len(phrase)] == phrase
                for i in range(len(program) - len(phrase) + 1))
            for program in chosen
        )
        assert support >= 2
    assert evaluations > 0
