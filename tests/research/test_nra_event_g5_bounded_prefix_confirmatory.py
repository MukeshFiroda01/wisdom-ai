import numpy as np
import pytest

from research.nra_event.benchmark_g5_bounded_prefix_confirmatory import run


def test_confirmatory_protocol_is_paired_and_exact():
    result = run(
        seeds=list(range(10, 20)),
        repeats=5,
        bootstrap_replicates=1000,
    )
    assert result["protocol"]["bootstrap_unit"] == "independent seed; depth conditions clustered within seed"
    assert result["summary"]["all_rows_exact_candidate_and_counter_equivalence"]
    assert len(result["raw"]) == 10 * 4
    assert set(result["depth_summaries"]) == {"2", "3", "4", "5"}
    assert all(row["exact_candidate_and_counter_equivalence"] for row in result["raw"])


def test_rejects_duplicate_seed_and_invalid_cache_limit():
    with pytest.raises(ValueError):
        run(seeds=[1] * 10)
    with pytest.raises(ValueError):
        run(cache_limit=0)
