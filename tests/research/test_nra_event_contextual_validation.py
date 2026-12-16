import numpy as np

from research.nra_event.benchmark_contextual_validation import (
    _validation_gate,
    _wilson,
    run,
)


class _Linear:
    def apply(self, row):
        return (float(row[0]),)


class _Biased:
    def apply(self, row):
        return (float(row[0] + 1.0),)


def test_validation_gate_rejects_no_real_improvement():
    rng = np.random.default_rng(12)
    x = rng.normal(size=(500, 1))
    y = x[:, 0] + rng.normal(scale=0.1, size=500)
    accepted, gain, lower = _validation_gate(_Linear(), _Biased(), x, y)
    assert not accepted
    assert lower < 0
    assert gain < 0


def test_wilson_interval_is_bounded_and_contains_rate():
    interval = _wilson(4, 10)
    assert interval is not None
    assert 0 <= interval[0] <= 0.4 <= interval[1] <= 1


def test_benchmark_keeps_validation_and_test_separate():
    result = run(tasks=1, seed=42)
    assert result["train_examples"] == 350
    assert result["validation_examples"] == 250
    assert result["test_examples"] == 400
    assert all(row["test_evaluated_only_after_validation_acceptance"] for row in result["results"])
