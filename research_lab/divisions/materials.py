"""Transparent candidate triage; scores are not measured material properties."""
from math import sqrt

def rank_candidates(candidates: dict[str, dict[str, tuple[float, float]]],
                    weights: dict[str, float]) -> list[dict[str, float | str]]:
    """Rank 0..1 property estimates with standard-uncertainty inputs.

    Each candidate maps criterion -> (estimated_score, standard_uncertainty).
    Criteria must exist in weights; all values are dimensionless and bounded [0,1].
    """
    if not weights or any(w < 0 for w in weights.values()) or sum(weights.values()) <= 0:
        raise ValueError("weights must be non-negative with a positive total")
    total = sum(weights.values())
    results = []
    for name, properties in candidates.items():
        if set(properties) != set(weights):
            raise ValueError(f"{name}: property criteria must exactly match weights")
        score = variance = 0.0
        for criterion, weight in weights.items():
            value, uncertainty = properties[criterion]
            if not 0 <= value <= 1 or uncertainty < 0:
                raise ValueError("scores must be in [0,1] and uncertainties non-negative")
            score += weight * value / total
            variance += (weight * uncertainty / total) ** 2
        results.append({"candidate": name, "score": score, "standard_uncertainty": sqrt(variance)})
    return sorted(results, key=lambda row: (-float(row["score"]), str(row["candidate"])))
