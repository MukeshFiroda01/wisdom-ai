import pytest

from research.nra_event.benchmark_g2_utility_library_size_sweep import run


def test_library_size_sweep_is_paired_and_keeps_heldout_tasks_out_of_selection():
    result = run(seeds=(101, 102), library_sizes=(4, 8), heldout_limit=12)
    assert result["protocol"]["heldout_never_used_for_selection"] is True
    assert result["protocol"]["library_sizes_predeclared"] == [4, 8]
    assert len(result["per_seed"]) == 2
    assert all(row["baseline"]["heldout"] == 12 for row in result["per_seed"])
    for seed in result["per_seed"]:
        assert [row["max_library_size"] for row in seed["library_sizes"]] == [4, 8]
        assert all(row["reuse"]["heldout"] == 12 for row in seed["library_sizes"])
        assert all(row["selected_macro_count"] <= row["max_library_size"] for row in seed["library_sizes"])
        for row in seed["library_sizes"]:
            assert row["total_lifecycle_wall_ms"] == pytest.approx(
                row["selection_wall_ms"] + row["serialization_wall_ms"] + row["reuse"]["reuse_wall_ms"]
            )
            assert row["total_lifecycle_cpu_ms"] == pytest.approx(
                row["selection_cpu_ms"] + row["serialization_cpu_ms"] + row["reuse_cpu_ms"]
            )
            assert row["end_to_end_wall_saving_fraction"] == pytest.approx(
                (row["baseline_wall_ms"] - row["total_lifecycle_wall_ms"]) / row["baseline_wall_ms"]
            )
            assert row["library_storage_bytes"] >= 0
            assert row["serialization_wall_ms"] >= 0
            assert row["serialization_cpu_ms"] >= 0
            assert row["candidate_discovery_wall_ms"] >= 0
    assert set(result["summaries_by_library_size"]) == {"4", "8"}
    for summary in result["summaries_by_library_size"].values():
        assert "end_to_end_wall_saving_seed_cluster_95_ci" in summary
        assert "mean_end_to_end_cpu_saving_fraction" in summary
        assert "mean_library_storage_bytes" in summary
