from datetime import datetime

from app.intelligence.marketplace_scoring import (
    MarketplaceScoringEngine,
)
from app.services.creative_memory_service import (
    CreativeMemoryService,
)
from app.services.learning_service import (
    LearningService,
)


class StrategyEngine:

    def __init__(self):

        self.strategies = []
        self.learning_service = LearningService()
        self.marketplace_scoring = MarketplaceScoringEngine()
        self.creative_memory_service = CreativeMemoryService()

    def get_adaptive_marketplaces(self):

        try:

            learning = self.learning_service.analyze()

            marketplace_analysis = learning.get(
                "marketplace_analysis",
                [],
            )

            if marketplace_analysis:

                ordered = sorted(
                    marketplace_analysis,
                    key=lambda item: (
                        item.get("confidence", 0),
                        item.get("success_rate", 0),
                        item.get("total_executions", 0),
                    ),
                    reverse=True,
                )

                result = []

                for item in ordered:

                    marketplace = item.get("marketplace")

                    if marketplace:
                        result.append(marketplace)

                if result:
                    return result

        except Exception:

            pass

        return [
            "tiktok_shop",
            "shopee",
            "mercado_livre",
            "amazon",
            "shopify",
        ]

    def get_creative_memory_feedback(self, sku):

        try:

            return self.creative_memory_service.strategy_feedback(
                sku=sku
            )

        except Exception:

            return {
                "scope": "unavailable",
                "has_performance_data": False,
                "recommended_hook": None,
                "recommended_creative_type": None,
                "recommended_marketplace": None,
                "repeat_creative": False,
                "marketplace_adjustments": {},
                "reason": (
                    "Creative Memory indisponível; "
                    "estratégia base preservada"
                ),
                "creative_learning_source": (
                    "creative_learning_engine"
                ),
                "total_records": 0,
                "top_hook_performance": [],
                "top_marketplace_performance": [],
            }

    def create_strategy(
        self,
        product_analysis,
        intelligence=None,
        creative_intelligence=None,
    ):

        sku = product_analysis.get("sku")

        classification = {}
        creative_strategy = []

        if intelligence:

            classification = intelligence.get(
                "classification",
                {},
            )

            intelligence_strategy = intelligence.get(
                "strategy",
                {},
            )

            creative_strategy = intelligence_strategy.get(
                "creative_strategy",
                [],
            )

        creative_memory_feedback = (
            self.get_creative_memory_feedback(sku)
        )

        marketplace_adjustments = (
            creative_memory_feedback.get(
                "marketplace_adjustments",
                {},
            )
        )

        marketplace_score = self.marketplace_scoring.score(
            classification,
            marketplace_adjustments=marketplace_adjustments,
        )

        ranked_marketplaces = self.marketplace_scoring.rank(
            marketplace_score
        )

        if not ranked_marketplaces:
            ranked_marketplaces = self.get_adaptive_marketplaces()

        creative_recommendation = {
            "recommended_hook": (
                creative_memory_feedback.get(
                    "recommended_hook"
                )
            ),
            "recommended_creative_type": (
                creative_memory_feedback.get(
                    "recommended_creative_type"
                )
            ),
            "repeat_creative": (
                creative_memory_feedback.get(
                    "repeat_creative",
                    False,
                )
            ),
            "learning_scope": (
                creative_memory_feedback.get(
                    "scope",
                    "global",
                )
            ),
            "reason": creative_memory_feedback.get(
                "reason",
                "Sem recomendação criativa disponível",
            ),
        }

        strategy = {
            "sku": sku,
            "marketplace_order": ranked_marketplaces,
            "marketplace_score": marketplace_score,
            "strategy_source": "adaptive_ai_strategy_engine",
            "learning_reference": "learning_engine",
            "creative_learning_reference": (
                "creative_learning_engine"
            ),
            "product_intelligence": {
                "classification": classification,
                "creative_strategy": creative_strategy,
            },
            "creative_intelligence": creative_intelligence,
            "creative_memory": creative_memory_feedback,
            "creative_recommendation": creative_recommendation,
            "publication_mode": "gradual",
            "delay_strategy": {
                "type": "smart_variable",
                "minimum_minutes": 10,
                "maximum_minutes": 15,
            },
            "optimization": [
                "title",
                "description",
                "keywords",
                "creative_hook",
                "creative_type",
                "marketplace_order",
            ],
            "created_at": datetime.utcnow().isoformat(),
        }

        self.strategies.append(strategy)

        return strategy

    def history(self):

        return self.strategies
