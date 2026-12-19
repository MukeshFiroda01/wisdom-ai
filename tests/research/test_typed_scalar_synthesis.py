"""Tests for the typed scalar-integer synthesis slice."""
import unittest

from research.nra_event.typed_scalar_synthesis import evaluate, synthesize_scalar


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
        result = synthesize_scalar(examples, max_cost=6, candidate_budget=2)
        self.assertIsNone(result.expression)
        self.assertEqual(result.candidates_examined, 2)
        self.assertTrue(result.budget_exhausted)

    def test_rejects_inconsistent_variable_schema(self):
        with self.assertRaises(ValueError):
            synthesize_scalar([({"x": 1}, 1), ({"y": 1}, 1)])


if __name__ == "__main__":
    unittest.main()
