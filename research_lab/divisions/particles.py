"""Exact energy and order parameter for a finite 1-D Ising ring."""

def ising_ring(spins: list[int], coupling_j: float = 1.0, field: float = 0.0) -> dict[str, float]:
    if len(spins) < 2 or any(s not in (-1, 1) for s in spins):
        raise ValueError("provide at least two spins, each exactly -1 or +1")
    interaction = -coupling_j * sum(spins[i] * spins[(i + 1) % len(spins)] for i in range(len(spins)))
    field_energy = -field * sum(spins)
    return {"energy": interaction + field_energy,
            "magnetisation_per_spin": sum(spins) / len(spins),
            "interaction_energy": interaction, "field_energy": field_energy}
