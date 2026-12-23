"""Narrow-beam exponential attenuation calculator (limited radiation model)."""
from math import exp

def narrow_beam_transmission(linear_attenuation_per_m: float, thickness_m: float) -> float:
    """Return I/I0 = exp(-mu*x); excludes buildup, scattering and layered effects."""
    if linear_attenuation_per_m < 0 or thickness_m < 0:
        raise ValueError("attenuation coefficient and thickness must be non-negative")
    return exp(-linear_attenuation_per_m * thickness_m)
