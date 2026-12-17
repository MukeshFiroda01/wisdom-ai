import pytest

from research.nra_event.benchmark_stateful_sample_efficiency_sweep import run_sweep


def test_sweep_keeps_seed_runs_and_aggregates_seed_level_medians():
    result = run_sweep(
        tasks=1,
        seeds=(11, 12),
        state_sizes=(2, 4),
        budgets=(1,),
        train_length=2,
        test_sequences=2,
    )
    assert len(result["runs"]) == 4
    random_rows = [
        row for row in result["aggregate"]
        if row["family"] == "random_mealy" and row["learner"] == "state_merging"
    ]
    assert len(random_rows) == 2
    for row in random_rows:
        assert row["seed_count"] == 2
        assert row["median_exact_rate"]["valid_seed_count"] == 2
        assert [item["seed"] for item in row["median_exact_rate"]["seed_values"]] == [11, 12]
        assert row["median_exact_rate"]["mad_across_seed_medians"] is not None


def test_sweep_rejects_duplicate_seeds_and_invalid_tiers():
    with pytest.raises(ValueError):
        run_sweep(tasks=1, seeds=(7, 7), state_sizes=(2,), budgets=(1,))
    with pytest.raises(ValueError):
        run_sweep(tasks=1, seeds=(7,), state_sizes=(2, 2), budgets=(1,))
    with pytest.raises(ValueError):
        run_sweep(tasks=1, seeds=(7,), state_sizes=(2,), budgets=(1, 1))
    with pytest.raises(ValueError):
        run_sweep(tasks=1, seeds=(7,), state_sizes=(0,), budgets=(1,))
    with pytest.raises(ValueError):
        run_sweep(tasks=1, seeds=(7,), state_sizes=(2,), budgets=(1,), train_length=0)
    with pytest.raises(ValueError):
        run_sweep(tasks=1, seeds=(7,), state_sizes=(2,), budgets=(1,), test_sequences=0)



def test_sweep_cli_writes_json_file(tmp_path, monkeypatch):
    import json
    import sys

    from research.nra_event.benchmark_stateful_sample_efficiency_sweep import main

    output = tmp_path / "sweep.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "benchmark_stateful_sample_efficiency_sweep",
            "--tasks", "1",
            "--seeds", "3",
            "--state-sizes", "2",
            "--budgets", "1",
            "--train-length", "2",
            "--test-sequences", "1",
            "--output", str(output),
        ],
    )
    main()
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["configuration"]["seeds"] == [3]
