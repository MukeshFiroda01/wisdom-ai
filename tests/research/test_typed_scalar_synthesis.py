"""Tests for the typed scalar-integer synthesis slice."""
import unittest

from research.nra_event.typed_scalar_synthesis import Expr, evaluate, synthesize_scalar


class TypedScalarSynthesisTests(unittest.TestCase):
    def test_synthesizes_addition(self):
        examples = [({"x": x, "y": y}, x + y) for x, y in [(-2, 5), (0, 3), (7, 9), (4, -8)]]
        result = synthesize_scalar(examples, max_cost=3)
        self.assertIsNotNone(result.expression)
        self.assertEqual([evaluate(result.expression, env) for env, _ in examples], [target for _, target in examples])

    def test_synthesizes_absolute_value(self):
        examples = [({"x": x}, abs(x)) for x in (-9, -1, 0, 2, 8)]
        result = synthesize_scalar(examples, max_cost=2)
        self.assertIsNotNone(result.expression)
        self.assertEqual([evaluate(result.expression, env) for env, _ in examples], [target for _, target in examples])

    def test_hard_candidate_budget(self):
        examples = [({"x": 1, "y": 2}, 99)]
        result = synthesize_scalar(examples, max_cost=3, candidate_budget=2)
        self.assertIsNone(result.expression)
        self.assertEqual(result.candidates_examined, 2)
        self.assertTrue(result.budget_exhausted)

    def test_rejects_float_constants_instead_of_silently_truncating(self):
        with self.assertRaises(TypeError):
            evaluate(Expr("const", (1.9,)), {})

    def test_rejects_malformed_expression_arity(self):
        with self.assertRaises(TypeError):
            evaluate(Expr("add", (Expr("const", (1,)),)), {})

    def test_rejects_boolean_values_in_integer_environment(self):
        with self.assertRaises(TypeError):
            evaluate(Expr("var", ("x",)), {"x": True})

    def test_scalar_synthesis_rejects_non_integer_targets(self):
        with self.assertRaises(TypeError):
            synthesize_scalar([({"x": 1}, True)])

    def test_scalar_synthesis_rejects_non_integer_inputs(self):
        with self.assertRaises(TypeError):
            synthesize_scalar([({"x": False}, 0)])

    def test_rejects_inconsistent_variable_schema(self):
        with self.assertRaises(ValueError):
            synthesize_scalar([({"x": 1}, 1), ({"y": 1}, 1)])



    def test_boolean_comparisons(self):
        from research.nra_event.typed_scalar_synthesis import BoolExpr, evaluate_bool, Expr
        self.assertTrue(evaluate_bool(BoolExpr("ne", Expr("var", ("x",)), Expr("const", (0,))), {"x": -3}))
        self.assertFalse(evaluate_bool(BoolExpr("lt", Expr("var", ("x",)), Expr("const", (0,))), {"x": 4}))

    def test_simultaneous_assignment_and_loop_execution(self):
        from research.nra_event.typed_scalar_synthesis import Assign, BoolExpr, Expr, ScalarProgram, While, execute_program
        a, b = Expr("var", ("a",)), Expr("var", ("b",))
        zero = Expr("const", (0,))
        program = ScalarProgram(While(BoolExpr("ne", a, zero), Assign((("a", Expr("mod", (b, a))), ("b", a)))), "b")
        import math
        for x, y in ((48, 18), (0, 7), (7, 0), (270, 192), (35, 64)):
            result = execute_program(program, {"a": x, "b": y})
            self.assertTrue(result.terminated)
            self.assertEqual(result.value, math.gcd(x, y))

    def test_loop_execution_budget(self):
        from research.nra_event.typed_scalar_synthesis import Assign, BoolExpr, Expr, ScalarProgram, While, execute_program
        x = Expr("var", ("x",))
        program = ScalarProgram(While(BoolExpr("truthy", x), Assign((("x", x),))), "x")
        result = execute_program(program, {"x": 1}, max_steps=3)
        self.assertFalse(result.terminated)
        self.assertEqual(result.steps, 3)



    def test_discovers_nonzero_condition(self):
        from research.nra_event.typed_scalar_synthesis import synthesize_boolean, evaluate_bool
        examples = [({"x": x}, x != 0) for x in (-5, -1, 0, 2, 9)]
        result = synthesize_boolean(examples, max_int_cost=1)
        self.assertIsNotNone(result.condition)
        self.assertEqual([evaluate_bool(result.condition, env) for env, _ in examples], [target for _, target in examples])

    def test_rejects_malformed_variable_and_constant_arity(self):
        with self.assertRaises(TypeError):
            evaluate(Expr("var", ("x", "extra")), {"x": 1})
        with self.assertRaises(TypeError):
            evaluate(Expr("const", (1, 2)), {})

    def test_boolean_synthesis_rejects_non_boolean_targets(self):
        from research.nra_event.typed_scalar_synthesis import synthesize_boolean
        with self.assertRaises(TypeError):
            synthesize_boolean([({"x": 1}, 1)])

    def test_boolean_synthesis_rejects_non_integer_inputs(self):
        from research.nra_event.typed_scalar_synthesis import synthesize_boolean
        with self.assertRaises(TypeError):
            synthesize_boolean([({"x": True}, True)])

    def test_truthy_rejects_an_unexpected_second_operand(self):
        from research.nra_event.typed_scalar_synthesis import BoolExpr, evaluate_bool
        with self.assertRaises(TypeError):
            evaluate_bool(BoolExpr("truthy", Expr("var", ("x",)), Expr("const", (1,))), {"x": 1})

    def test_numeric_budgets_reject_boolean_values(self):
        from research.nra_event.typed_scalar_synthesis import synthesize_boolean
        with self.assertRaises(TypeError):
            synthesize_scalar([({"x": 1}, 1)], max_cost=True)
        with self.assertRaises(TypeError):
            synthesize_boolean([({"x": 1}, True)], candidate_budget=True)

    def test_execution_step_limit_rejects_boolean(self):
        from research.nra_event.typed_scalar_synthesis import Assign, BoolExpr, ScalarProgram, While, execute_program
        x = Expr("var", ("x",))
        program = ScalarProgram(While(BoolExpr("truthy", x), Assign((("x", Expr("const", (0,))),))), "x")
        with self.assertRaises(TypeError):
            execute_program(program, {"x": 1}, max_steps=True)

    def test_boolean_candidate_budget_is_enforced_lazily(self):
        from research.nra_event.typed_scalar_synthesis import synthesize_boolean
        result = synthesize_boolean([({"x": 1}, False), ({"x": 2}, False)], max_int_cost=1, candidate_budget=1)
        self.assertIsNone(result.condition)
        self.assertEqual(result.candidates_examined, 1)
        self.assertTrue(result.budget_exhausted)

    def test_scalar_enumeration_stops_before_unbounded_cost_expansion(self):
        result = synthesize_scalar([({"x": 1}, 999)], max_cost=20, candidate_budget=8)
        self.assertIsNone(result.expression)
        self.assertEqual(result.candidates_examined, 8)
        self.assertTrue(result.budget_exhausted)


    def test_discovers_simultaneous_state_transition_from_demonstrations(self):
        from research.nra_event.typed_scalar_synthesis import (
            Assign, evaluate, synthesize_transition,
        )
        pairs = ((48, 18), (18, 48), (7, 0), (35, 64), (-7, 3), (19, -5))
        demonstrations = [
            ({"a": a, "b": b}, {"a": b % a, "b": a})
            for a, b in pairs
        ]
        result = synthesize_transition(
            demonstrations, max_cost=3, candidate_budget_per_output=10_000
        )
        self.assertTrue(result.complete)
        self.assertEqual({name for name, _ in result.updates}, {"a", "b"})
        update = dict(result.updates)
        for before, after in demonstrations:
            self.assertEqual(evaluate(update["a"], before), after["a"])
            self.assertEqual(evaluate(update["b"], before), after["b"])

    def test_transition_synthesis_rejects_inconsistent_state_schema(self):
        from research.nra_event.typed_scalar_synthesis import synthesize_transition
        with self.assertRaises(ValueError):
            synthesize_transition([
                ({"x": 1}, {"y": 2}),
                ({"z": 1}, {"y": 2}),
            ])


    def test_loop_synthesis_rejects_mismatched_condition_and_transition_state(self):
        from research.nra_event.typed_scalar_synthesis import synthesize_loop_program
        with self.assertRaises(ValueError):
            synthesize_loop_program(
                [({"a": 1}, True)],
                [({"b": 1}, {"b": 0})],
                return_variable="b",
            )

    def test_loop_synthesis_rejects_transition_outside_inferred_guard(self):
        from research.nra_event.typed_scalar_synthesis import synthesize_loop_program
        result = synthesize_loop_program(
            [({"x": 0}, True), ({"x": 1}, False), ({"x": 2}, False)],
            [({"x": 1}, {"x": 0})],
            return_variable="x",
            max_condition_cost=1,
            max_update_cost=1,
            candidate_budget_per_search=100,
        )
        self.assertIsNone(result.program)

    def test_discovers_one_loop_program_from_guard_and_transition_demonstrations(self):
        import math
        from research.nra_event.typed_scalar_synthesis import (
            synthesize_loop_program, execute_program,
        )
        condition_examples = [
            ({"a": a, "b": b}, a != 0)
            for a, b in ((0, 7), (0, 0), (1, 9), (4, 7), (12, 5), (35, 64))
        ]
        transition_demonstrations = [
            ({"a": a, "b": b}, {"a": b % a, "b": a})
            for a, b in ((1, 9), (4, 7), (12, 5), (35, 64), (48, 18), (270, 192))
        ]
        result = synthesize_loop_program(
            condition_examples,
            transition_demonstrations,
            return_variable="b",
            max_condition_cost=1,
            max_update_cost=3,
            candidate_budget_per_search=10_000,
        )
        self.assertIsNotNone(result.program)
        # Exhaustively validate a held-out positive/zero grid rather than
        # relying on only a handful of hand-picked examples.
        for a in range(21):
            for b in range(21):
                execution = execute_program(result.program, {"a": a, "b": b})
                self.assertTrue(execution.terminated, (a, b))
                self.assertEqual(execution.value, math.gcd(a, b), (a, b))



    def test_loop_synthesis_rejects_initialization_schema_change(self):
        from research.nra_event.typed_scalar_synthesis import synthesize_loop_program
        with self.assertRaises(ValueError):
            synthesize_loop_program(
                [({"x": 0}, False), ({"x": 1}, True)],
                [({"x": 1}, {"x": 0})],
                return_variable="x",
                max_condition_cost=1,
                max_update_cost=1,
                initialization_demonstrations=[({"x": 1}, {"y": 1})],
            )

    def test_loop_synthesis_rejects_return_demo_unknown_variable(self):
        from research.nra_event.typed_scalar_synthesis import synthesize_loop_program
        with self.assertRaises(ValueError):
            synthesize_loop_program(
                [({"x": 0}, False), ({"x": 1}, True)],
                [({"x": 1}, {"x": 0})],
                return_variable="x",
                max_condition_cost=1,
                max_update_cost=1,
                return_demonstrations=[({"not_in_state": 2}, 2)],
            )

    def test_discovers_signed_gcd_with_learned_initialization_and_return(self):
        import math
        from research.nra_event.typed_scalar_synthesis import (
            synthesize_loop_program, execute_program,
        )
        # Initial-state demonstrations teach magnitude normalization.
        initialization = [
            ({"a": a, "b": b}, {"a": abs(a), "b": abs(b)})
            for a, b in ((-7, 3), (8, -5), (-12, -5), (0, -9), (14, 0), (6, 10))
        ]
        # The guard and loop transition are learned on normalized states.
        condition_examples = [
            ({"a": a, "b": b}, a != 0)
            for a, b in ((0, 7), (0, 0), (1, 9), (4, 7), (12, 5), (35, 64))
        ]
        transitions = [
            ({"a": a, "b": b}, {"a": b % a, "b": a})
            for a, b in ((1, 9), (4, 7), (12, 5), (35, 64), (48, 18), (270, 192))
        ]
        # The return demonstration teaches abs(final_b), not a GCD-specific rule.
        returns = [({"b": b}, abs(b)) for b in (-19, -4, 0, 3, 17)]
        result = synthesize_loop_program(
            condition_examples, transitions, return_variable="b",
            max_condition_cost=1, max_update_cost=3,
            candidate_budget_per_search=10_000,
            initialization_demonstrations=initialization,
            return_demonstrations=returns,
        )
        self.assertIsNotNone(result.program)
        demonstration_pairs = {
            (a, b)
            for source in (initialization, condition_examples, transitions)
            for state, _ in source
            for a, b in [(state["a"], state["b"])]
        }
        heldout_count = 0
        for a in range(-20, 21):
            for b in range(-20, 21):
                execution = execute_program(result.program, {"a": a, "b": b})
                self.assertTrue(execution.terminated, (a, b))
                self.assertEqual(execution.value, math.gcd(a, b), (a, b))
                if (a, b) not in demonstration_pairs:
                    heldout_count += 1
        grid_demonstration_pairs = {
            (a, b) for a, b in demonstration_pairs
            if -20 <= a <= 20 and -20 <= b <= 20
        }
        self.assertEqual(heldout_count, 1681 - len(grid_demonstration_pairs))
        self.assertEqual(heldout_count, 1670)
        self.assertGreater(heldout_count, 1600)


    def test_assignment_rejects_duplicate_targets(self):
        from research.nra_event.typed_scalar_synthesis import Assign, Expr
        value = Expr("const", (1,))
        with self.assertRaises(ValueError):
            Assign((("x", value), ("x", value)))

    def test_loop_budget_does_not_hide_missing_return_variable(self):
        from research.nra_event.typed_scalar_synthesis import (
            Assign, BoolExpr, Expr, ScalarProgram, While, execute_program,
        )
        x = Expr("var", ("x",))
        program = ScalarProgram(
            While(BoolExpr("truthy", x), Assign((("x", x),))),
            "missing",
        )
        with self.assertRaises(KeyError):
            execute_program(program, {"x": 1}, max_steps=0)


if __name__ == "__main__":
    unittest.main()
