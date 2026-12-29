import pytest

from research.nra_event.benchmark_g6_compositional_noise import _seed_run
from research.nra_event.benchmark_g6_episode_budget_sweep import run


def test_seed_run_scales_component_and_direct_training_sequences_together():
    result = _seed_run(101, component_episodes=8)
    audits = list(result["split_audit"].values())
    assert len(audits) == 16
    assert all(row["component_unique_train_sequences"] == 16 for row in audits)
    assert all(row["direct_unique_train_sequences"] == 4 for row in audits)
    assert all(row["heldout_unique_sequences"] == 100 for row in audits)
    assert all(row["component_train_test_overlap"] == 0 for row in audits)
    assert all(row["direct_train_test_overlap"] == 0 for row in audits)


def test_episode_budget_validation_rejects_odd_or_duplicate_values():
    with pytest.raises(ValueError, match="even integers"):
        run(tuple(range(10)), episode_budgets=(7,))
    with pytest.raises(ValueError, match="unique"):
        run(tuple(range(10)), episode_budgets=(8, 8))


def test_episode_budget_requires_ten_unique_seeds():
    with pytest.raises(ValueError, match="ten unique"):
        run((1, 2, 3), episode_budgets=(8,))
