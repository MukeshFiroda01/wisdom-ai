import pytest

from research.nra_event.benchmark_g2_pair_lookahead_selector import (
    CANDIDATE_SHORTLIST_SIZE,
    _break_even_reuse_tasks,
    _pair_lookahead,
    run,
)
from research.nra_event.benchmark_shared_mechanism_discovery import MOTIFS, TAILS, _task_grid
from research.nra_event.benchmark_g2_unseen_compositions import _examples


def test_pair_lookahead_evaluates_predeclared_singletons_and_pairs_only():
    train_pairs, _ = _task_grid()
    training = []
    for index, (mi, ti) in enumerate(train_pairs):
        examples, _ = _examples(MOTIFS[mi] + (TAILS[ti],), 20261201 + index, train_count=6)
        training.append(examples)
    result = _pair_lookahead(training, shortlist_size=4)
    assert result["subset_evaluations"] == 1 + 4 + 6
    assert len(result["selected_phrases"]) <= 2
    assert result["training_selected_solved"] >= result["training_baseline_solved"]
    assert result["shortlist_size"] == 4


def test_pair_lookahead_rejects_invalid_shortlist():
    with pytest.raises(ValueError, match="shortlist_size"):
        run(tuple(range(10)), shortlist_size=1)


def test_pair_lookahead_requires_ten_unique_seeds():
    with pytest.raises(ValueError, match="ten unique"):
        run((1, 2, 3), shortlist_size=CANDIDATE_SHORTLIST_SIZE)


def test_pair_lookahead_accounts_for_full_discovery_and_search_cost():
    train_pairs, _ = _task_grid()
    training = []
    for index, (mi, ti) in enumerate(train_pairs):
        examples, _ = _examples(MOTIFS[mi] + (TAILS[ti],), 20261241 + index, train_count=6)
        training.append(examples)
    result = _pair_lookahead(training, shortlist_size=4)
    for key in (
        "discovery_wall_ms",
        "discovery_cpu_ms",
        "search_wall_ms",
        "search_cpu_ms",
        "total_selection_wall_ms",
        "total_selection_cpu_ms",
    ):
        assert result[key] >= 0.0
    assert result["total_selection_wall_ms"] == pytest.approx(
        result["discovery_wall_ms"] + result["search_wall_ms"]
    )
    assert result["total_selection_cpu_ms"] == pytest.approx(
        result["discovery_cpu_ms"] + result["search_cpu_ms"]
    )


def test_break_even_reuse_tasks_includes_setup_and_per_task_saving():
    assert _break_even_reuse_tasks(100.0, 10.0, 8.0) == 50
    assert _break_even_reuse_tasks(0.0, 10.0, 8.0) == 0
    assert _break_even_reuse_tasks(100.0, 10.0, 10.0) is None
    assert _break_even_reuse_tasks(100.0, 10.0, 11.0) is None


@pytest.mark.parametrize(
    "costs",
    [
        (-1.0, 10.0, 8.0),
        (float("nan"), 10.0, 8.0),
        (True, 10.0, 8.0),
    ],
)
def test_break_even_reuse_rejects_invalid_costs(costs):
    with pytest.raises(ValueError, match="finite numeric|non-negative"):
        _break_even_reuse_tasks(*costs)
