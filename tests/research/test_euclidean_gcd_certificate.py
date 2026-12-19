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


def test_accepts_equivalent_integer_truthiness_guard() -> None:
    program = canonical_program()
    equivalent_loop = While(BoolExpr("truthy", var("a")), program.loop.body)
    equivalent = ScalarProgram(
        equivalent_loop, program.return_variable, program.initial_assign, program.return_expression
    )
    assert certify_euclidean_gcd_program(equivalent, input_a="x", input_b="y") is not None


def test_rejects_wrong_loop_guard() -> None:
    program = canonical_program()
    bad_loop = While(BoolExpr("truthy", var("b")), program.loop.body)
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


def test_certifies_actual_signed_gcd_program_synthesized_from_demonstrations() -> None:
    from research.nra_event.typed_scalar_synthesis import synthesize_loop_program

    initialization = [
        ({"a": a, "b": b}, {"a": abs(a), "b": abs(b)})
        for a, b in ((-7, 3), (8, -5), (-12, -5), (0, -9), (14, 0), (6, 10))
    ]
    condition_examples = [
        ({"a": a, "b": b}, a != 0)
        for a, b in ((0, 7), (0, 0), (1, 9), (4, 7), (12, 5), (35, 64))
    ]
    transitions = [
        ({"a": a, "b": b}, {"a": b % a, "b": a})
        for a, b in ((1, 9), (4, 7), (12, 5), (35, 64), (48, 18), (270, 192))
    ]
    returns = [({"b": b}, abs(b)) for b in (-19, -4, 0, 3, 17)]

    result = synthesize_loop_program(
        condition_examples,
        transitions,
        return_variable="b",
        max_condition_cost=1,
        max_update_cost=3,
        candidate_budget_per_search=10_000,
        initialization_demonstrations=initialization,
        return_demonstrations=returns,
    )
    assert result.program is not None
    certificate = certify_euclidean_gcd_program(result.program)
    assert certificate is not None
