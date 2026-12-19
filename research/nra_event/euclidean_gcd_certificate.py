"""Structural checker for the canonical Euclidean GCD program.

A successful check certifies only that the AST has the exact shape covered by
the Euclidean invariant/variant proof. It does not certify the synthesiser,
interpreter implementation, or arbitrary equivalent programs.
"""
from __future__ import annotations

from dataclasses import dataclass

from research.nra_event.typed_scalar_synthesis import (
    Assign,
    BoolExpr,
    Expr,
    ScalarProgram,
    While,
)


@dataclass(frozen=True)
class EuclideanGCDCertificate:
    input_a: str
    input_b: str
    state_a: str
    state_b: str
    proof_rule: str = "euclidean_remainder_invariant_and_decreasing_variant"


def _is_var(expr: object, name: str) -> bool:
    return isinstance(expr, Expr) and expr.op == "var" and expr.args == (name,)


def _is_const(expr: object, value: int) -> bool:
    return (
        isinstance(expr, Expr)
        and expr.op == "const"
        and len(expr.args) == 1
        and type(expr.args[0]) is int
        and expr.args[0] == value
    )


def _is_abs_of(expr: object, name: str) -> bool:
    return (
        isinstance(expr, Expr)
        and expr.op == "abs"
        and len(expr.args) == 1
        and _is_var(expr.args[0], name)
    )


def certify_euclidean_gcd_program(
    program: ScalarProgram,
    *,
    input_a: str = "a",
    input_b: str = "b",
    state_a: str = "a",
    state_b: str = "b",
) -> EuclideanGCDCertificate | None:
    """Return a certificate iff program exactly matches the proved AST schema."""
    names = (input_a, input_b, state_a, state_b)
    if any(not isinstance(name, str) or not name for name in names):
        raise ValueError("all variable names must be non-empty strings")
    if input_a == input_b or state_a == state_b:
        raise ValueError("input and state variable pairs must be distinct")
    if input_a == state_b or input_b == state_a:
        return None
    if not isinstance(program, ScalarProgram) or not isinstance(program.loop, While):
        return None

    initial = program.initial_assign
    if not isinstance(initial, Assign) or len(initial.updates) != 2:
        return None
    initial_updates = dict(initial.updates)
    if set(initial_updates) != {state_a, state_b}:
        return None
    if not _is_abs_of(initial_updates[state_a], input_a):
        return None
    if not _is_abs_of(initial_updates[state_b], input_b):
        return None

    loop = program.loop
    if not isinstance(loop.condition, BoolExpr):
        return None
    exact_nonzero_comparison = (
        loop.condition.op == "ne"
        and loop.condition.right is not None
        and _is_var(loop.condition.left, state_a)
        and _is_const(loop.condition.right, 0)
    )
    equivalent_truthiness_guard = (
        loop.condition.op == "truthy"
        and loop.condition.right is None
        and _is_var(loop.condition.left, state_a)
    )
    if not (exact_nonzero_comparison or equivalent_truthiness_guard):
        return None

    if not isinstance(loop.body, Assign) or len(loop.body.updates) != 2:
        return None
    updates = dict(loop.body.updates)
    if set(updates) != {state_a, state_b}:
        return None
    remainder = updates[state_a]
    if not (
        isinstance(remainder, Expr)
        and remainder.op == "mod"
        and len(remainder.args) == 2
        and _is_var(remainder.args[0], state_b)
        and _is_var(remainder.args[1], state_a)
    ):
        return None
    if not _is_var(updates[state_b], state_a):
        return None

    if program.return_variable is not None:
        return None
    if not _is_abs_of(program.return_expression, state_b):
        return None

    return EuclideanGCDCertificate(input_a, input_b, state_a, state_b)
