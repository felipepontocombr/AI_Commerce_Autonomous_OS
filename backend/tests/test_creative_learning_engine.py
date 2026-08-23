import unittest

from app.creative_memory.creative_learning_engine import (
    CreativeLearningEngine,
)


class CreativeLearningEngineTestCase(unittest.TestCase):

    def setUp(self):
        self.engine = CreativeLearningEngine()

    def test_recommends_best_hook_with_actionable_signal(self):

        analysis = self.engine.analyze(
            [
                {
                    "marketplace": "mercado_livre",
                    "creative_type": "problem_solution",
                    "hook": "Sua casa está realmente protegida?",
                    "views": 2000,
                    "clicks": 180,
                    "sales": 24,
                },
                {
                    "marketplace": "amazon",
                    "creative_type": "explanation",
                    "hook": "Veja como proteger sua casa",
                    "views": 1800,
                    "clicks": 90,
                    "sales": 8,
                },
            ],
            scope="sku:023",
        )

        feedback = analysis["strategy_feedback"]

        self.assertEqual(
            feedback["recommended_hook"],
            "Sua casa está realmente protegida?",
        )
        self.assertEqual(
            feedback["recommended_marketplace"],
            "mercado_livre",
        )
        self.assertTrue(feedback["repeat_creative"])

    def test_does_not_override_strategy_with_weak_signal(self):

        analysis = self.engine.analyze(
            [
                {
                    "marketplace": "amazon",
                    "creative_type": "explanation",
                    "hook": "Amostra pequena",
                    "views": 10,
                    "clicks": 1,
                    "sales": 1,
                }
            ],
            scope="sku:999",
        )

        feedback = analysis["strategy_feedback"]

        self.assertIsNone(feedback["recommended_hook"])
        self.assertFalse(feedback["repeat_creative"])


if __name__ == "__main__":
    unittest.main()
