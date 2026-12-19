import pytest

from research.nra_event.typed_program import (
    Assign,
    AssignMany,
    Expr,
    If,
    Return,
    StepLimitExceeded,
    While,
    binary,
    const,
    execute,
    unary,
    var,
)


def test_typed_integer_and_boolean_expression_evaluation() -> None:
    program = (
        Assign("c", binary("add", var("a"), binary("mul", var("b"), const(2)))),
        If(binary("gt", var("c"), const(5)), (Return(var("c")),), (Return(const(0)),)),
    )
    assert execute(program, {"a": 1, "b": 3}) == 7
    assert execute(program, {"a": 1, "b": 1}) == 0


def test_bounded_while_loop_executes_state_updates() -> None:
    program = (
        While(
            binary("gt", var("n"), const(0)),
            (Assign("n", binary("sub", var("n"), const(1))),),
        ),
        Return(var("n")),
    )
    assert execute(program, {"n": 7}) == 0


def test_loop_step_budget_stops_non_terminating_program() -> None:
    program = (
        While(const(True), (Assign("n", binary("add", var("n"), const(1))),)),
        Return(var("n")),
    )
    with pytest.raises(StepLimitExceeded):
        execute(program, {"n": 0}, max_steps=10)


def test_modulo_by_zero_is_not_silently_recovered() -> None:
    program = (Return(binary("mod", var("a"), var("b"))),)
    with pytest.raises(ZeroDivisionError):
        execute(program, {"a": 8, "b": 0})


def test_boolean_not_is_type_checked() -> None:
    program = (Return(unary("neg", var("n"))),)
    assert execute(program, {"n": 4}) == -4
    with pytest.raises(TypeError):
        execute((If(unary("not", var("n")), (Return(const(1)),)),), {"n": 1})



def test_execute_rejects_boolean_step_budget() -> None:
    with pytest.raises(TypeError, match="max_steps must be an integer"):
        execute((Return(const(1)),), {}, max_steps=True)


def test_boolean_and_short_circuits_false_left_operand() -> None:
    expression = binary("and", const(False), binary("eq", binary("mod", const(1), const(0)), const(0)))
    program = (If(expression, (Return(const(1)),), (Return(const(0)),)),)
    assert execute(program, {}) == 0


def test_boolean_or_short_circuits_true_left_operand() -> None:
    expression = binary("or", const(True), binary("eq", binary("mod", const(1), const(0)), const(0)))
    program = (If(expression, (Return(const(1)),), (Return(const(0)),)),)
    assert execute(program, {}) == 1


def test_equality_rejects_mixed_boolean_and_integer_operands() -> None:
    with pytest.raises(TypeError, match="same scalar type"):
        execute((If(binary("eq", const(True), const(1)), (Return(const(1)),)),), {})

    with pytest.raises(TypeError, match="same scalar type"):
        execute((If(binary("ne", const(False), const(0)), (Return(const(1)),)),), {})


def test_equality_accepts_same_typed_operands() -> None:
    assert execute((If(binary("eq", const(True), const(True)), (Return(const(1)),), (Return(const(0)),)),), {}) == 1
    assert execute((If(binary("ne", const(2), const(3)), (Return(const(1)),), (Return(const(0)),)),), {}) == 1


def test_interpreter_rejects_non_scalar_constants_and_environment_values() -> None:
    with pytest.raises(TypeError, match="integer or boolean scalar"):
        const(1.5)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="program inputs must be integers"):
        execute((Return(var("n")),), {"n": True})  # type: ignore[dict-item]

    malformed = (Return(Expr("const", (1.5,))),)
    with pytest.raises(TypeError, match="integer or boolean scalar"):
        execute(malformed, {})


def test_parallel_assignment_reads_old_values() -> None:
    program = (
        AssignMany(("a", "b"), (var("b"), var("a"))),
        Return(var("a")),
    )
    assert execute(program, {"a": 3, "b": 9}) == 9
