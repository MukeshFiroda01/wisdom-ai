"""Small typed imperative DSL and bounded interpreter for synthesis research.

The interpreter is task-neutral. It provides integer expressions, boolean
conditions, assignments, conditionals, bounded loops, and returns. Search
procedures live separately so the execution semantics can be tested without
baking a task-specific solver into the runtime.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias

Scalar: TypeAlias = int | bool
Env: TypeAlias = dict[str, Scalar]


@dataclass(frozen=True)
class Expr:
    op: str
    args: tuple[Expr | Scalar | str, ...]


@dataclass(frozen=True)
class Assign:
    name: str
    value: Expr


@dataclass(frozen=True)
class AssignMany:
    names: tuple[str, ...]
    values: tuple[Expr, ...]


@dataclass(frozen=True)
class If:
    condition: Expr
    then_body: tuple[Statement, ...]
    else_body: tuple[Statement, ...] = ()


@dataclass(frozen=True)
class While:
    condition: Expr
    body: tuple[Statement, ...]


@dataclass(frozen=True)
class Return:
    value: Expr


Statement: TypeAlias = Assign | AssignMany | If | While | Return


class StepLimitExceeded(RuntimeError):
    """Raised when a program exceeds its explicit interpreter step budget."""


def var(name: str) -> Expr:
    return Expr("var", (name,))


def const(value: Scalar) -> Expr:
    _as_scalar(value)
    return Expr("const", (value,))


def unary(op: str, value: Expr) -> Expr:
    if op not in {"not", "neg", "abs"}:
        raise ValueError(f"unsupported unary operator: {op}")
    return Expr(op, (value,))


def binary(op: str, left: Expr, right: Expr) -> Expr:
    if op not in {"add", "sub", "mul", "mod", "eq", "ne", "lt", "le", "gt", "ge", "and", "or"}:
        raise ValueError(f"unsupported binary operator: {op}")
    return Expr(op, (left, right))


def evaluate(expr: Expr, env: Env) -> Scalar:
    if expr.op == "const":
        return _as_scalar(expr.args[0])
    if expr.op == "var":
        name = expr.args[0]
        if not isinstance(name, str) or name not in env:
            raise KeyError(f"undefined variable: {name}")
        return _as_scalar(env[name])
    # Logical operators use short-circuit semantics: an irrelevant right-hand
    # operand must not be evaluated.
    if expr.op == "and":
        left_value = _as_bool(evaluate(expr.args[0], env))  # type: ignore[arg-type]
        return left_value and _as_bool(evaluate(expr.args[1], env))  # type: ignore[arg-type]
    if expr.op == "or":
        left_value = _as_bool(evaluate(expr.args[0], env))  # type: ignore[arg-type]
        return left_value or _as_bool(evaluate(expr.args[1], env))  # type: ignore[arg-type]
    values = [evaluate(arg, env) if isinstance(arg, Expr) else arg for arg in expr.args]
    if expr.op == "not":
        return not _as_bool(values[0])
    if expr.op == "neg":
        return -_as_int(values[0])
    if expr.op == "abs":
        return abs(_as_int(values[0]))
    left = values[0]
    right = values[1]
    if expr.op == "add":
        return _as_int(left) + _as_int(right)
    if expr.op == "sub":
        return _as_int(left) - _as_int(right)
    if expr.op == "mul":
        return _as_int(left) * _as_int(right)
    if expr.op == "mod":
        divisor = _as_int(right)
        if divisor == 0:
            raise ZeroDivisionError("modulo by zero")
        return _as_int(left) % divisor
    if expr.op in {"eq", "ne"}:
        if type(left) is not type(right):
            raise TypeError(
                "equality operands must have the same scalar type, "
                f"got {type(left).__name__} and {type(right).__name__}"
            )
        return left == right if expr.op == "eq" else left != right
    if expr.op == "lt":
        return _as_int(left) < _as_int(right)
    if expr.op == "le":
        return _as_int(left) <= _as_int(right)
    if expr.op == "gt":
        return _as_int(left) > _as_int(right)
    if expr.op == "ge":
        return _as_int(left) >= _as_int(right)
    raise ValueError(f"unknown expression operator: {expr.op}")


def _as_scalar(value: object) -> Scalar:
    if type(value) is bool:
        return value
    if type(value) is int:
        return value
    raise TypeError(f"expected integer or boolean scalar, got {type(value).__name__}")


def _as_int(value: Scalar) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"expected integer, got {type(value).__name__}")
    return value


def _as_bool(value: Scalar) -> bool:
    if not isinstance(value, bool):
        raise TypeError(f"expected boolean, got {type(value).__name__}")
    return value


def execute(
    program: tuple[Statement, ...],
    inputs: dict[str, int],
    *,
    max_steps: int = 10_000,
) -> int:
    """Execute a program and return its integer result under a hard step budget."""
    if type(max_steps) is not int:
        raise TypeError("max_steps must be an integer")
    if max_steps < 1:
        raise ValueError("max_steps must be positive")
    if any(not isinstance(name, str) for name in inputs):
        raise TypeError("input variable names must be strings")
    if any(type(value) is not int for value in inputs.values()):
        raise TypeError("program inputs must be integers")
    env: Env = dict(inputs)
    remaining = max_steps

    def run_block(block: tuple[Statement, ...]) -> int | None:
        nonlocal remaining
        for statement in block:
            remaining -= 1
            if remaining < 0:
                raise StepLimitExceeded("program exceeded interpreter step budget")
            if isinstance(statement, Assign):
                env[statement.name] = evaluate(statement.value, env)
            elif isinstance(statement, AssignMany):
                if len(statement.names) != len(statement.values) or len(set(statement.names)) != len(statement.names):
                    raise ValueError("parallel assignment requires unique names and matching values")
                computed = [evaluate(value, env) for value in statement.values]
                env.update(zip(statement.names, computed))
            elif isinstance(statement, If):
                chosen = statement.then_body if _as_bool(evaluate(statement.condition, env)) else statement.else_body
                result = run_block(chosen)
                if result is not None:
                    return result
            elif isinstance(statement, While):
                while _as_bool(evaluate(statement.condition, env)):
                    remaining -= 1
                    if remaining < 0:
                        raise StepLimitExceeded("program exceeded interpreter step budget")
                    result = run_block(statement.body)
                    if result is not None:
                        return result
            elif isinstance(statement, Return):
                return _as_int(evaluate(statement.value, env))
            else:
                raise TypeError(f"unknown statement: {type(statement).__name__}")
        return None

    result = run_block(program)
    if result is None:
        raise RuntimeError("program terminated without returning a value")
    return result
