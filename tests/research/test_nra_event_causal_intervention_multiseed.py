from __future__ import annotations

import numpy as np
import pytest

from research.nra_event.benchmark_causal_intervention_multiseed import (
    run_multiseed_sensitivity,
)


def test_multiseed_sensitivity_reports_paired_seed_results_and_intervals():
    result = run_multiseed_sensitivity(
        seeds=[11, 13, 17, 19, 23],
        observational_samples=200,
        intervention_sizes=[50, 100],
        test_samples=200,
        confounder_strengths=[0.5, 3.0],
    )
    assert len(result["summaries"]) == 4
    assert len(result["per_seed"]) == 20
    for summary in result["summaries"]:
        assert summary["seed_count"] == 5
        low, high = summary["relative_reduction_bootstrap_95"]
        assert np.isfinite(low) and np.isfinite(high)
        assert low <= high
        assert len(summary["per_seed_relative_reductions"]) == 5


def test_multiseed_sensitivity_requires_five_distinct_seeds():
    with pytest.raises(ValueError):
        run_multiseed_sensitivity(
            seeds=[1, 1, 2, 3],
            observational_samples=100,
            intervention_sizes=[50],
            test_samples=100,
            confounder_strengths=[1.0],
        )


def test_multiseed_sensitivity_rejects_nonpositive_confounder_strength():
    with pytest.raises(ValueError):
        run_multiseed_sensitivity(
            seeds=[1, 2, 3, 4, 5],
            observational_samples=100,
            intervention_sizes=[50],
            test_samples=100,
            confounder_strengths=[0.0],
        )
