"""Tiny falsifiable primitive-discovery baseline: infer an affine map from examples."""
from fractions import Fraction
from typing import Iterable

def discover_affine(examples: Iterable[tuple[int, int]]) -> tuple[Fraction, Fraction]:
    """Return (a,b) for y=a*x+b; reject insufficient or inconsistent demonstrations."""
    pairs = list(examples)
    if len(pairs) < 2:
        raise ValueError("at least two demonstrations are required")
    x0, y0 = pairs[0]
    anchor = next(((x, y) for x, y in pairs[1:] if x != x0), None)
    if anchor is None:
        raise ValueError("demonstrations must contain at least two distinct inputs")
    x1, y1 = anchor
    a = Fraction(y1 - y0, x1 - x0)
    b = Fraction(y0) - a * x0
    if any(a * x + b != y for x, y in pairs):
        raise ValueError("demonstrations do not share one exact affine rule")
    return a, b

def predict(model: tuple[Fraction, Fraction], x: int) -> Fraction:
    a, b = model
    return a * x + b
