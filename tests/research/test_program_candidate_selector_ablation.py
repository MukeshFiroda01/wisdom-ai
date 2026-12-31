from __future__ import annotations

import pytest

from research.nra_event.program_candidate_induction import (
    discover_joint_library,
    select_candidates_by_global_compression_cost,
)


def test_global_compression_selector_is_deterministic_and_counts_evaluations():
    candidates = (
        (("reverse", "sort"), ("sort", "reverse")),
        (("reverse", "sort"), ("sort", "reverse")),
        (("reverse", "sort"), ("sort", "reverse")),
    )
    first = select_candidates_by_global_compression_cost(
        candidates, max_phrase_length=2, min_task_support=2, max_sweeps=3
    )
    second = select_candidates_by_global_compression_cost(
        candidates, max_phrase_length=2, min_task_support=2, max_sweeps=3
    )
    assert first == second
    assert first[2] > 0
    assert len(first[0]) == len(candidates)


def test_discovery_exposes_global_selector_as_explicit_ablation():
    task_examples = (
        (((1, 2, 3), (2, 3, 4)), ((4, 5), (5, 6))),
        (((2, 4, 6), (3, 5, 7)), ((7, 9), (8, 10))),
    )
    result = discover_joint_library(
        task_examples,
        max_depth=1,
        max_phrase_length=2,
        min_task_support=2,
        candidate_selector="global_compression_cost",
    )
    assert result["candidate_selector"] == "global_compression_cost"
    assert result["selector_evaluations"] > 0
    assert len(result["chosen_programs"]) == 2


def test_discovery_rejects_unknown_selector():
    with pytest.raises(ValueError, match="candidate_selector"):
        discover_joint_library(
            ((((1,), (2,)),),),
            max_depth=1,
            candidate_selector="oracle",
        )
