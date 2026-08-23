from app.services.learning_service import (
    LearningService,
)


class MarketplaceScoringEngine:

    def __init__(self):

        self.learning_service = LearningService()

    def score(
        self,
        classification,
        marketplace_adjustments=None,
    ):

        scores = {
            "tiktok_shop": 50,
            "shopee": 50,
            "mercado_livre": 50,
            "amazon": 50,
            "shopify": 50,
        }

        category = classification.get(
            "category_group",
            "",
        )

        selling_style = classification.get(
            "selling_style",
            "",
        )

        #
        # ELETRÔNICOS
        #

        if category == "electronics":

            scores["amazon"] += 20
            scores["mercado_livre"] += 15

        #
        # PRODUTO DEMONSTRÁVEL
        #

        if selling_style == "demonstration":

            scores["tiktok_shop"] += 25
            scores["shopee"] += 10

        #
        # SOLUÇÃO DE PROBLEMA
        #

        if selling_style == "problem_solution":

            scores["mercado_livre"] += 20
            scores["amazon"] += 15

        #
        # CONSULTAR APRENDIZADO DE PUBLICAÇÃO
        #

        try:

            learning = self.learning_service.analyze()

            marketplace_analysis = learning.get(
                "marketplace_analysis",
                [],
            )

            for item in marketplace_analysis:

                marketplace = item.get("marketplace")

                confidence = item.get(
                    "confidence",
                    0,
                )

                if marketplace in scores:

                    scores[marketplace] += int(
                        confidence * 10
                    )

        except Exception:

            pass

        #
        # CREATIVE MEMORY PERFORMANCE FEEDBACK
        #

        adjustments = marketplace_adjustments or {}

        for marketplace, adjustment in adjustments.items():

            if marketplace not in scores:
                continue

            try:
                normalized_adjustment = float(adjustment)
            except (TypeError, ValueError):
                normalized_adjustment = 0.0

            scores[marketplace] += normalized_adjustment

        return {
            marketplace: round(
                max(0.0, min(float(score), 100.0)),
                2,
            )
            for marketplace, score in scores.items()
        }

    def rank(self, scores):

        return sorted(
            scores,
            key=lambda marketplace: scores[marketplace],
            reverse=True,
        )
