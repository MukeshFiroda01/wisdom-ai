from research.nra_event.robust_polynomial_discovery import (
    discover_robust_polynomial_primitive,
)


def test_robust_discovery_recovers_cubic_with_two_small_noisy_observations():
    coefficients = (2, -1, 1, 1)
    xs = (-3, -2, -1, 0, 1, 2, 3)
    rows = [
        (x, sum(c * x**power for power, c in enumerate(coefficients)))
        for x in xs
    ]
    rows[1] = (rows[1][0], rows[1][1] + 1)
    rows[5] = (rows[5][0], rows[5][1] - 1)

    result = discover_robust_polynomial_primitive(
        tuple(rows), max_degree=3, tolerance=1, min_inliers=6
    )

    assert result.coefficients == coefficients
    assert result.inlier_count == 7
    assert result.observation_count == 7
    assert result.max_inlier_residual == 1


def test_robust_discovery_recovers_clean_polynomial_exactly():
    coefficients = (-2, 3, 1)
    xs = (-4, -2, 0, 1, 3, 5)
    rows = tuple(
        (x, sum(c * x**power for power, c in enumerate(coefficients)))
        for x in xs
    )

    result = discover_robust_polynomial_primitive(
        rows, max_degree=2, tolerance=0, min_inliers=6
    )

    assert result.coefficients == coefficients
    assert result.inlier_count == len(rows)


def test_robust_discovery_abstains_when_consensus_is_insufficient():
    rows = ((-3, 8), (-2, -5), (-1, 7), (0, 2), (1, 19), (2, -8), (3, 4))

    try:
        discover_robust_polynomial_primitive(
            rows, max_degree=2, tolerance=0, min_inliers=6
        )
    except ValueError:
        pass
    else:
        raise AssertionError("expected abstention when no candidate reaches consensus")
