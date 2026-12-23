"""Energy accounting for a storage/conversion cycle."""

def cycle_accounting(input_energy_j: float, useful_output_j: float) -> dict[str, float]:
    if input_energy_j <= 0 or useful_output_j < 0:
        raise ValueError("input must be positive and useful output non-negative")
    if useful_output_j > input_energy_j * (1 + 1e-12):
        raise ValueError("output exceeds input; check system boundary or measurements")
    losses = max(0.0, input_energy_j - useful_output_j)
    return {"input_j": input_energy_j, "useful_output_j": useful_output_j,
            "losses_j": losses, "round_trip_efficiency": useful_output_j / input_energy_j}
