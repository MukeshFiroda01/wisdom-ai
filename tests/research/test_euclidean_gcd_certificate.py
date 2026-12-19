from research.nra_event.euclidean_gcd_certificate import certify_euclidean_gcd_program
from research.nra_event.typed_scalar_synthesis import Assign, BoolExpr, Expr, ScalarProgram, While


def var(name: str) -> Expr:
    return Expr("var", (name,))


def const(value: int) -> Expr:
    return Expr("const", (value,))


def canonical_program() -> ScalarProgram:
    return ScalarProgram(
        loop=While(
            BoolExpr("ne", var("a"), const(0)),
            Assign((("a", Expr("mod", (var("b"), var("a")))), ("b", var("a")))),
        ),
        return_variable=None,
        initial_assign=Assign((("a", Expr("abs", (var("x"),))), ("b", Expr("abs", (var("y"),))))),
        return_expression=Expr("abs", (var("b"),)),
    )


def test_certifies_exact_canonical_euclidean_gcd_ast() -> None:
    certificate = certify_euclidean_gcd_program(canonical_program(), input_a="x", input_b="y")
    assert certificate is not None
    assert certificate.proof_rule == "euclidean_remainder_invariant_and_decreasing_variant"


def test_rejects_program_without_absolute_value_initialization() -> None:
    program = canonical_program()
    bad_initial = Assign((("a", var("x")), ("b", Expr("abs", (var("y"),)))))
    bad = ScalarProgram(program.loop, program.return_variable, bad_initial, program.return_expression)
    assert certify_euclidean_gcd_program(bad, input_a="x", input_b="y") is None


def test_rejects_wrong_loop_guard() -> None:
    program = canonical_program()
    bad_loop = While(BoolExpr("truthy", var("a")), program.loop.body)
    bad = ScalarProgram(bad_loop, program.return_variable, program.initial_assign, program.return_expression)
    assert certify_euclidean_gcd_program(bad, input_a="x", input_b="y") is None


def test_rejects_non_euclidean_transition() -> None:
    program = canonical_program()
    bad_body = Assign((("a", Expr("mod", (var("a"), var("b")))), ("b", var("a"))))
    bad_loop = While(program.loop.condition, bad_body)
    bad = ScalarProgram(bad_loop, program.return_variable, program.initial_assign, program.return_expression)
    assert certify_euclidean_gcd_program(bad, input_a="x", input_b="y") is None


def test_rejects_wrong_return_expression() -> None:
    program = canonical_program()
    bad = ScalarProgram(program.loop, "b", program.initial_assign, None)
    assert certify_euclidean_gcd_program(bad, input_a="x", input_b="y") is None


def test_rejects_extra_state_updates() -> None:
    program = canonical_program()
    bad_body = Assign(program.loop.body.updates + (("extra", const(0)),))
    bad_loop = While(program.loop.condition, bad_body)
    bad = ScalarProgram(bad_loop, program.return_variable, program.initial_assign, program.return_expression)
    assert certify_euclidean_gcd_program(bad, input_a="x", input_b="y") is None
