"""Dimensional-consistency checker for equations represented as unit exponents."""
from collections import Counter

def dimensions_match(lhs: dict[str, int], rhs: dict[str, int]) -> bool:
    """Compare base-dimension exponent maps, e.g. M,L,T; absent dimensions mean 0."""
    return Counter({k: v for k, v in lhs.items() if v}) == Counter({k: v for k, v in rhs.items() if v})

def require_dimensions_match(lhs: dict[str, int], rhs: dict[str, int]) -> None:
    if not dimensions_match(lhs, rhs):
        raise ValueError(f"dimension mismatch: lhs={lhs}, rhs={rhs}")
