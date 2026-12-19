"""Typed scalar and one-loop program synthesis from demonstrations.

Provides an explicit integer/Boolean AST, bounded expression enumeration,
simultaneous state updates, a one-loop interpreter, and composition of
demonstration-inferred guards and state transitions. It is not a general
program synthesiser and does not prove termination or semantic correctness.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from time import perf_counter
from typing import Sequence, cast


@dataclass(frozen=True)
class Expr:
    op: str
    args: tuple["Expr | int | str", ...]


def _require_int(value: object, *, context: str) -> int:
    if type(value) is not int:
        raise TypeError(f"{context} must be an integer, got {type(value).__name__}")
    return cast(int, value)


def _validate_integer_environment(env: dict[str, int]) -> None:
    if any(not isinstance(name, str) for name in env):
        raise TypeError("variable names must be strings")
    for name, value in env.items():
        _require_int(value, context=f"variable {name!r}")


def evaluate(expr: Expr, env: dict[str, int]) -> int:
    _validate_integer_environment(env)
    op = expr.op
    if op == "var":
        if len(expr.args) != 1:
            raise TypeError("var requires exactly one variable-name operand")
        name = expr.args[0]
        if not isinstance(name, str):
            raise TypeError("variable expression name must be a string")
        return env[name]
    if op == "const":
        if len(expr.args) != 1:
            raise TypeError("const requires exactly one integer operand")
        return _require_int(expr.args[0], context="integer constant")
    if op in {"add", "sub", "mul", "mod"} and (
        len(expr.args) != 2 or any(not isinstance(arg, Expr) for arg in expr.args)
    ):
        raise TypeError(f"operator {op} requires exactly two expression operands")
    if op in {"neg", "abs"} and (
        len(expr.args) != 1 or not isinstance(expr.args[0], Expr)
    ):
        raise TypeError(f"operator {op} requires exactly one expression operand")
    if op not in {"add", "sub", "mul", "mod", "neg", "abs", "var", "const"}:
        raise ValueError(f"unknown expression operator: {op}")
    values = [evaluate(arg, env) for arg in expr.args if isinstance(arg, Expr)]
    if op == "add":
        return values[0] + values[1]
    if op == "sub":
        return values[0] - values[1]
    if op == "mul":
        return values[0] * values[1]
    if op == "mod":
        if values[1] == 0:
            raise ZeroDivisionError
        return values[0] % values[1]
    if op == "neg":
        return -values[0]
    if op == "abs":
        return abs(values[0])
    raise ValueError(f"unknown expression operator: {op}")


def _by_cost(
    variable_names: Sequence[str],
    max_cost: int,
    candidate_limit: int,
) -> tuple[dict[int, list[Expr]], bool]:
    """Build cost buckets without ever retaining more than candidate_limit nodes."""
    base = [
        *(Expr("var", (name,)) for name in variable_names),
        *(Expr("const", (value,)) for value in (-1, 0, 1)),
    ]
    buckets: dict[int, list[Expr]] = {}
    retained = 0
    truncated = False
    buckets[1] = base[:candidate_limit]
    retained = len(buckets[1])
    if len(base) > candidate_limit:
        return buckets, True
    for cost in range(2, max_cost + 1):
        found: list[Expr] = []
        seen: set[Expr] = set()
        def add(expr: Expr) -> bool:
            nonlocal retained, truncated
            if expr in seen:
                return True
            if retained >= candidate_limit:
                truncated = True
                return False
            seen.add(expr)
            found.append(expr)
            retained += 1
            return True
        for child_cost in range(1, cost):
            if child_cost + 1 != cost:
                continue
            for child in buckets.get(child_cost, []):
                if not add(Expr("neg", (child,))) or not add(Expr("abs", (child,))):
                    break
            if truncated:
                break
        if not truncated:
            for left_cost in range(1, cost - 1):
                right_cost = cost - 1 - left_cost
                for left, right in product(buckets.get(left_cost, []), buckets.get(right_cost, [])):
                    for op in ("add", "sub", "mul", "mod"):
                        if not add(Expr(op, (left, right))):
                            break
                    if truncated:
                        break
                if truncated:
                    break
        buckets[cost] = found
        if truncated:
            break
    return buckets, truncated


@dataclass(frozen=True)
class ScalarSynthesisResult:
    expression: Expr | None
    candidates_examined: int
    elapsed_ms: float
    budget_exhausted: bool


def synthesize_scalar(
    examples: Sequence[tuple[dict[str, int], int]],
    *,
    max_cost: int = 5,
    candidate_budget: int = 100_000,
) -> ScalarSynthesisResult:
    """Find the first expression matching all examples within a hard budget."""
    if not examples:
        raise ValueError("at least one example is required")
    for env, target in examples:
        _validate_integer_environment(env)
        _require_int(target, context="synthesis target")
    if type(max_cost) is not int or type(candidate_budget) is not int:
        raise TypeError("max_cost and candidate_budget must be integers")
    if max_cost < 1 or candidate_budget < 1:
        raise ValueError("max_cost and candidate_budget must be positive")
    names = tuple(sorted(examples[0][0]))
    if any(tuple(sorted(env)) != names for env, _ in examples):
        raise ValueError("all examples must provide the same variables")
    started = perf_counter()
    buckets, truncated = _by_cost(names, max_cost, candidate_budget)
    examined = 0
    for cost in range(1, max_cost + 1):
        for expr in buckets.get(cost, []):
            if examined >= candidate_budget:
                return ScalarSynthesisResult(None, examined, (perf_counter() - started) * 1000, True)
            examined += 1
            try:
                if all(evaluate(expr, env) == target for env, target in examples):
                    return ScalarSynthesisResult(expr, examined, (perf_counter() - started) * 1000, False)
            except (KeyError, ZeroDivisionError):
                continue
    return ScalarSynthesisResult(None, examined, (perf_counter() - started) * 1000, truncated)


@dataclass(frozen=True)
class BoolExpr:
    op: str
    left: Expr
    right: Expr | None = None


def evaluate_bool(expr: BoolExpr, env: dict[str, int]) -> bool:
    left = evaluate(expr.left, env)
    if expr.op == "truthy":
        if expr.right is not None:
            raise TypeError("truthy requires exactly one integer expression")
        return left != 0
    if expr.right is None:
        raise ValueError(f"operator {expr.op} requires two operands")
    right = evaluate(expr.right, env)
    operations = {
        "eq": lambda: left == right,
        "ne": lambda: left != right,
        "lt": lambda: left < right,
        "le": lambda: left <= right,
        "gt": lambda: left > right,
        "ge": lambda: left >= right,
    }
    try:
        return operations[expr.op]()
    except KeyError as exc:
        raise ValueError(f"unknown boolean operator: {expr.op}") from exc


@dataclass(frozen=True)
class Assign:
    # All right-hand sides are evaluated against the pre-assignment state.
    updates: tuple[tuple[str, Expr], ...]

    def __post_init__(self) -> None:
        names = [name for name, _ in self.updates]
        if len(names) != len(set(names)):
            raise ValueError("assignment target names must be unique")


@dataclass(frozen=True)
class While:
    condition: BoolExpr
    body: Assign


@dataclass(frozen=True)
class ScalarProgram:
    loop: While
    return_variable: str | None = None
    initial_assign: Assign | None = None
    return_expression: Expr | None = None


@dataclass(frozen=True)
class ExecutionResult:
    value: int
    steps: int
    terminated: bool


def execute_program(
    program: ScalarProgram,
    inputs: dict[str, int],
    *,
    max_steps: int = 10_000,
) -> ExecutionResult:
    """Execute a typed one-loop program with simultaneous assignment semantics."""
    if type(max_steps) is not int:
        raise TypeError("max_steps must be an integer")
    if max_steps < 0:
        raise ValueError("max_steps must be non-negative")
    _validate_integer_environment(inputs)
    state = dict(inputs)
    if program.initial_assign is not None:
        initial_values = {
            name: evaluate(expr, state)
            for name, expr in program.initial_assign.updates
        }
        state.update(initial_values)
    steps = 0
    while evaluate_bool(program.loop.condition, state):
        if steps >= max_steps:
            if program.return_expression is not None:
                value = evaluate(program.return_expression, state)
            elif program.return_variable is not None:
                if program.return_variable not in state:
                    raise KeyError(program.return_variable)
                value = state[program.return_variable]
            else:
                raise ValueError("program requires a return variable or expression")
            return ExecutionResult(value, steps, False)
        updates = {name: evaluate(expr, state) for name, expr in program.loop.body.updates}
        state.update(updates)
        steps += 1
    if program.return_expression is not None:
        value = evaluate(program.return_expression, state)
    elif program.return_variable is not None:
        if program.return_variable not in state:
            raise KeyError(program.return_variable)
        value = state[program.return_variable]
    else:
        raise ValueError("program requires a return variable or expression")
    return ExecutionResult(value, steps, True)


@dataclass(frozen=True)
class BoolSynthesisResult:
    condition: BoolExpr | None
    candidates_examined: int
    elapsed_ms: float
    budget_exhausted: bool


def synthesize_boolean(
    examples: Sequence[tuple[dict[str, int], bool]],
    *,
    max_int_cost: int = 2,
    candidate_budget: int = 100_000,
) -> BoolSynthesisResult:
    """Enumerate typed comparisons lazily under a bounded memory/candidate budget."""
    if not examples:
        raise ValueError("at least one example is required")
    for env, target in examples:
        _validate_integer_environment(env)
        if type(target) is not bool:
            raise TypeError("Boolean synthesis targets must be booleans")
    if type(max_int_cost) is not int or type(candidate_budget) is not int:
        raise TypeError("max_int_cost and candidate_budget must be integers")
    if max_int_cost < 1 or candidate_budget < 1:
        raise ValueError("max_int_cost and candidate_budget must be positive")
    names = tuple(sorted(examples[0][0]))
    if any(tuple(sorted(env)) != names for env, _ in examples):
        raise ValueError("all examples must provide the same variables")
    started = perf_counter()
    integer_buckets, truncated = _by_cost(names, max_int_cost, candidate_budget)
    expressions = [
        expr for cost in range(1, max_int_cost + 1)
        for expr in integer_buckets.get(cost, [])
    ]

    def conditions():
        for expr in expressions:
            yield BoolExpr("truthy", expr)
        for left in expressions:
            for right in expressions:
                for op in ("eq", "ne", "lt", "le", "gt", "ge"):
                    yield BoolExpr(op, left, right)

    examined = 0
    for condition in conditions():
        if examined >= candidate_budget:
            return BoolSynthesisResult(None, examined, (perf_counter() - started) * 1000, True)
        examined += 1
        try:
            if all(evaluate_bool(condition, env) is target for env, target in examples):
                return BoolSynthesisResult(condition, examined, (perf_counter() - started) * 1000, False)
        except (KeyError, ZeroDivisionError):
            continue
    return BoolSynthesisResult(None, examined, (perf_counter() - started) * 1000, truncated)



@dataclass(frozen=True)
class TransitionSynthesisResult:
    updates: tuple[tuple[str, Expr], ...]
    candidates_examined: int
    elapsed_ms: float
    complete: bool
    budget_exhausted: bool


def synthesize_transition(
    demonstrations: Sequence[tuple[dict[str, int], dict[str, int]]],
    *,
    max_cost: int = 5,
    candidate_budget_per_output: int = 100_000,
) -> TransitionSynthesisResult:
    """Discover simultaneous state updates from before/after demonstrations.

    Each output variable is synthesised independently from the same pre-state.
    The resulting Assign semantics are simultaneous, not sequential.
    """
    if not demonstrations:
        raise ValueError("at least one transition demonstration is required")
    if candidate_budget_per_output < 1:
        raise ValueError("candidate_budget_per_output must be positive")
    input_names = tuple(sorted(demonstrations[0][0]))
    output_names = tuple(sorted(demonstrations[0][1]))
    if not output_names:
        raise ValueError("at least one output variable is required")
    for before, after in demonstrations:
        if tuple(sorted(before)) != input_names:
            raise ValueError("all pre-states must provide the same variables")
        if tuple(sorted(after)) != output_names:
            raise ValueError("all post-states must provide the same variables")
    started = perf_counter()
    updates: list[tuple[str, Expr]] = []
    total_examined = 0
    exhausted = False
    for output_name in output_names:
        scalar_examples = [(before, after[output_name]) for before, after in demonstrations]
        result = synthesize_scalar(
            scalar_examples,
            max_cost=max_cost,
            candidate_budget=candidate_budget_per_output,
        )
        total_examined += result.candidates_examined
        if result.expression is None:
            exhausted = exhausted or result.budget_exhausted
            return TransitionSynthesisResult(
                tuple(updates), total_examined,
                (perf_counter() - started) * 1000, False, exhausted,
            )
        updates.append((output_name, result.expression))
    return TransitionSynthesisResult(
        tuple(updates), total_examined,
        (perf_counter() - started) * 1000, True, exhausted,
    )



@dataclass(frozen=True)
class LoopSynthesisResult:
    program: ScalarProgram | None
    candidates_examined: int
    elapsed_ms: float
    budget_exhausted: bool


def synthesize_loop_program(
    condition_examples: Sequence[tuple[dict[str, int], bool]],
    transition_demonstrations: Sequence[tuple[dict[str, int], dict[str, int]]],
    *,
    return_variable: str,
    max_condition_cost: int = 2,
    max_update_cost: int = 5,
    candidate_budget_per_search: int = 100_000,
    initialization_demonstrations: Sequence[tuple[dict[str, int], dict[str, int]]] | None = None,
    return_demonstrations: Sequence[tuple[dict[str, int], int]] | None = None,
) -> LoopSynthesisResult:
    """Infer a one-loop program by separately learning its guard and update.

    This composes two demonstration-driven searches; it does not infer nested
    control flow, prove termination, or establish correctness beyond validation.
    """
    if not condition_examples or not transition_demonstrations:
        raise ValueError("condition and transition demonstrations are required")
    condition_names = tuple(sorted(condition_examples[0][0]))
    transition_names = tuple(sorted(transition_demonstrations[0][0]))
    if condition_names != transition_names:
        raise ValueError("condition and transition demonstrations must use the same state variables")
    if any(tuple(sorted(env)) != condition_names for env, _ in condition_examples):
        raise ValueError("condition demonstrations have inconsistent state variables")
    if any(tuple(sorted(before)) != transition_names for before, _ in transition_demonstrations):
        raise ValueError("transition demonstrations have inconsistent pre-state variables")
    if return_variable not in set(transition_demonstrations[0][1]) | set(transition_names):
        raise ValueError("return_variable is absent from the program state")
    started = perf_counter()
    condition_result = synthesize_boolean(
        condition_examples,
        max_int_cost=max_condition_cost,
        candidate_budget=candidate_budget_per_search,
    )
    if condition_result.condition is None:
        return LoopSynthesisResult(
            None, condition_result.candidates_examined,
            (perf_counter() - started) * 1000,
            condition_result.budget_exhausted,
        )
    transition_result = synthesize_transition(
        transition_demonstrations,
        max_cost=max_update_cost,
        candidate_budget_per_output=candidate_budget_per_search,
    )
    examined = condition_result.candidates_examined + transition_result.candidates_examined
    if not transition_result.complete:
        return LoopSynthesisResult(
            None, examined, (perf_counter() - started) * 1000,
            condition_result.budget_exhausted or transition_result.budget_exhausted,
        )
    # A transition demonstration must be a state in which the inferred
    # loop guard is active; otherwise the separately inferred pieces cannot
    # form one coherent loop from the supplied evidence.
    if any(
        not evaluate_bool(condition_result.condition, before)
        for before, _ in transition_demonstrations
    ):
        return LoopSynthesisResult(
            None, examined, (perf_counter() - started) * 1000,
            condition_result.budget_exhausted or transition_result.budget_exhausted,
        )
    output_names = {name for name, _ in transition_result.updates}
    if return_variable not in output_names and not any(
        return_variable in before for before, _ in transition_demonstrations
    ):
        raise ValueError("return_variable is absent from the program state")
    initial_assign = None
    initial_budget_exhausted = False
    if initialization_demonstrations is not None:
        if any(tuple(sorted(before)) != condition_names for before, _ in initialization_demonstrations):
            raise ValueError("initialization demonstrations must use the program input state")
        if any(
            tuple(sorted(after)) != condition_names
            for _, after in initialization_demonstrations
        ):
            raise ValueError("initialization must preserve the program state schema")
        initial_result = synthesize_transition(
            initialization_demonstrations,
            max_cost=max_update_cost,
            candidate_budget_per_output=candidate_budget_per_search,
        )
        examined += initial_result.candidates_examined
        if not initial_result.complete:
            return LoopSynthesisResult(
                None, examined, (perf_counter() - started) * 1000,
                condition_result.budget_exhausted or transition_result.budget_exhausted
                or initial_result.budget_exhausted,
            )
        initial_budget_exhausted = initial_result.budget_exhausted
        initial_assign = Assign(initial_result.updates)

    return_expression = None
    return_budget_exhausted = False
    if return_demonstrations is not None:
        final_state_names = set(condition_names) | output_names
        if any(
            not set(env).issubset(final_state_names)
            for env, _ in return_demonstrations
        ):
            raise ValueError("return demonstrations may only use program state variables")
        return_result = synthesize_scalar(
            return_demonstrations,
            max_cost=max_update_cost,
            candidate_budget=candidate_budget_per_search,
        )
        examined += return_result.candidates_examined
        if return_result.expression is None:
            return LoopSynthesisResult(
                None, examined, (perf_counter() - started) * 1000,
                condition_result.budget_exhausted or transition_result.budget_exhausted
                or return_result.budget_exhausted,
            )
        return_expression = return_result.expression
        return_budget_exhausted = return_result.budget_exhausted
    elif return_variable not in output_names and not any(
        return_variable in before for before, _ in transition_demonstrations
    ):
        raise ValueError("return_variable is absent from the program state")

    program = ScalarProgram(
        While(condition_result.condition, Assign(transition_result.updates)),
        return_variable if return_expression is None else None,
        initial_assign,
        return_expression,
    )
    return LoopSynthesisResult(
        program, examined, (perf_counter() - started) * 1000,
        condition_result.budget_exhausted or transition_result.budget_exhausted
        or initial_budget_exhausted or return_budget_exhausted,
    )
