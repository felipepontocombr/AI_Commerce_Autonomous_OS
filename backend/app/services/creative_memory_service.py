from datetime import datetime

from app.creative_memory.creative_learning_engine import (
    CreativeLearningEngine,
)
from app.creative_memory.creative_memory_repository import (
    CreativeMemoryRepository,
)


class CreativeMemoryService:

    def __init__(
        self,
        repository=None,
        learning_engine=None,
    ):

        self.repository = (
            repository
            or CreativeMemoryRepository()
        )

        self.learning_engine = (
            learning_engine
            or CreativeLearningEngine()
        )

    def register_performance(self, performance):

        normalized = self._normalize_performance(performance)

        return self.repository.create(normalized)

    def history(
        self,
        sku=None,
        marketplace=None,
        creative_type=None,
        limit=500,
    ):

        return self.repository.history(
            sku=sku,
            marketplace=(
                marketplace.strip().lower()
                if marketplace
                else None
            ),
            creative_type=(
                creative_type.strip().lower()
                if creative_type
                else None
            ),
            limit=limit,
        )

    def analyze(self, sku=None):

        records = self.repository.history(
            sku=sku,
            limit=5000,
        )

        scope = (
            f"sku:{sku}"
            if sku
            else "global"
        )

        return self.learning_engine.analyze(
            records,
            scope=scope,
        )

    def strategy_feedback(self, sku=None):

        sku_records = []

        if sku:
            sku_records = self.repository.history(
                sku=sku,
                limit=5000,
            )

        if sku_records:
            analysis = self.learning_engine.analyze(
                sku_records,
                scope=f"sku:{sku}",
            )
        else:
            global_records = self.repository.history(
                limit=5000,
            )
            analysis = self.learning_engine.analyze(
                global_records,
                scope="global",
            )

        feedback = {
            **analysis.get(
                "strategy_feedback",
                {},
            )
        }

        if not sku_records and sku:
            feedback["recommended_hook"] = None
            feedback["recommended_creative_type"] = None
            feedback["repeat_creative"] = False

            if analysis.get("total_records", 0) > 0:
                feedback["reason"] = (
                    "Sem histórico específico do SKU; "
                    "aplicados somente sinais globais seguros "
                    "de marketplace"
                )
            else:
                feedback["reason"] = (
                    "Sem histórico específico ou global; "
                    "estratégia base preservada"
                )

        return {
            **feedback,
            "creative_learning_source": analysis.get(
                "creative_learning_source"
            ),
            "total_records": analysis.get(
                "total_records",
                0,
            ),
            "top_hook_performance": (
                analysis.get("hook_performance", [])[:3]
            ),
            "top_marketplace_performance": (
                analysis.get(
                    "marketplace_performance",
                    [],
                )[:5]
            ),
        }

    def _normalize_performance(self, performance):

        sku = str(
            performance.get("sku") or ""
        ).strip()
        marketplace = str(
            performance.get("marketplace") or ""
        ).strip().lower()
        creative_type = str(
            performance.get("creative_type") or ""
        ).strip().lower()
        hook = str(
            performance.get("hook") or ""
        ).strip()

        if not sku:
            raise ValueError("SKU é obrigatório")

        if not marketplace:
            raise ValueError("Marketplace é obrigatório")

        if not creative_type:
            raise ValueError("Creative type é obrigatório")

        if not hook:
            raise ValueError("Hook é obrigatório")

        views = self._non_negative_int(
            performance.get("views", 0),
            "views",
        )
        clicks = self._non_negative_int(
            performance.get("clicks", 0),
            "clicks",
        )
        sales = self._non_negative_int(
            performance.get("sales", 0),
            "sales",
        )

        if clicks > views:
            raise ValueError(
                "Clicks não pode ser maior que views"
            )

        if sales > clicks:
            raise ValueError(
                "Sales não pode ser maior que clicks"
            )

        calculated_conversion_rate = (
            (sales / clicks) * 100
            if clicks > 0
            else 0.0
        )

        provided_conversion_rate = performance.get(
            "conversion_rate"
        )

        if provided_conversion_rate is None:
            conversion_rate = calculated_conversion_rate
        else:
            try:
                conversion_rate = float(
                    provided_conversion_rate
                )
            except (TypeError, ValueError) as error:
                raise ValueError(
                    "Conversion rate deve ser numérico"
                ) from error

            if conversion_rate < 0 or conversion_rate > 100:
                raise ValueError(
                    "Conversion rate deve estar entre 0 e 100"
                )

        return {
            "sku": sku,
            "marketplace": marketplace,
            "creative_type": creative_type,
            "hook": hook,
            "views": views,
            "clicks": clicks,
            "sales": sales,
            "conversion_rate": round(
                conversion_rate,
                4,
            ),
            "created_at": datetime.utcnow(),
        }

    def _non_negative_int(self, value, field_name):

        try:
            normalized = int(value or 0)
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"{field_name} deve ser inteiro"
            ) from error

        if normalized < 0:
            raise ValueError(
                f"{field_name} não pode ser negativo"
            )

        return normalized
