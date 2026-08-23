from collections import defaultdict
from datetime import UTC
from datetime import datetime


class CreativeLearningEngine:

    def analyze(self, performance_records, scope="global"):

        records = performance_records or []

        hook_stats = defaultdict(self._empty_stats)
        marketplace_stats = defaultdict(self._empty_stats)
        creative_type_stats = defaultdict(self._empty_stats)

        totals = self._empty_stats()

        for record in records:

            hook = str(record.get("hook") or "").strip()
            marketplace = str(
                record.get("marketplace") or "unknown"
            ).strip().lower()
            creative_type = str(
                record.get("creative_type") or "unknown"
            ).strip().lower()

            metrics = {
                "records": 1,
                "views": self._safe_int(record.get("views")),
                "clicks": self._safe_int(record.get("clicks")),
                "sales": self._safe_int(record.get("sales")),
            }

            self._accumulate(totals, metrics)
            self._accumulate(marketplace_stats[marketplace], metrics)
            self._accumulate(creative_type_stats[creative_type], metrics)

            if hook:
                self._accumulate(hook_stats[hook], metrics)
                hook_stats[hook]["creative_types"].add(creative_type)
                hook_stats[hook]["marketplaces"].add(marketplace)

        hook_performance = self._rank_dimension(
            hook_stats,
            dimension_name="hook",
        )

        marketplace_performance = self._rank_dimension(
            marketplace_stats,
            dimension_name="marketplace",
        )

        creative_type_performance = self._rank_dimension(
            creative_type_stats,
            dimension_name="creative_type",
        )

        total_metrics = self._finalize_stats(totals)

        best_hook = (
            hook_performance[0]
            if hook_performance
            else None
        )

        best_marketplace = (
            marketplace_performance[0]
            if marketplace_performance
            else None
        )

        best_creative_type = (
            creative_type_performance[0]
            if creative_type_performance
            else None
        )

        marketplace_adjustments = {
            item["marketplace"]: self._marketplace_adjustment(item)
            for item in marketplace_performance
        }

        repeat_recommendations = self._build_repeat_recommendations(
            hook_performance
        )

        actionable_hook = (
            best_hook
            if self._is_actionable(best_hook)
            else None
        )

        actionable_creative_type = (
            best_creative_type
            if self._is_actionable(best_creative_type)
            else None
        )

        actionable_marketplace = (
            best_marketplace
            if best_marketplace
            and best_marketplace.get("confidence", 0) >= 0.05
            else None
        )

        strategy_feedback = {
            "scope": scope,
            "has_performance_data": bool(records),
            "has_actionable_signal": bool(
                actionable_hook
                or actionable_creative_type
                or actionable_marketplace
            ),
            "recommended_hook": (
                actionable_hook.get("hook")
                if actionable_hook
                else None
            ),
            "recommended_creative_type": (
                actionable_creative_type.get("creative_type")
                if actionable_creative_type
                else None
            ),
            "recommended_marketplace": (
                actionable_marketplace.get("marketplace")
                if actionable_marketplace
                else None
            ),
            "repeat_creative": bool(repeat_recommendations),
            "marketplace_adjustments": marketplace_adjustments,
            "reason": self._build_reason(
                actionable_hook,
                actionable_marketplace,
                actionable_creative_type,
                has_records=bool(records),
            ),
        }

        return {
            "creative_learning_source": "creative_learning_engine",
            "scope": scope,
            "total_records": len(records),
            "total_performance": total_metrics,
            "hook_performance": hook_performance,
            "marketplace_performance": marketplace_performance,
            "creative_type_performance": creative_type_performance,
            "repeat_recommendations": repeat_recommendations,
            "strategy_feedback": strategy_feedback,
            "analyzed_at": datetime.now(UTC).isoformat(),
        }

    def _empty_stats(self):

        return {
            "records": 0,
            "views": 0,
            "clicks": 0,
            "sales": 0,
            "creative_types": set(),
            "marketplaces": set(),
        }

    def _accumulate(self, target, metrics):

        target["records"] += metrics.get("records", 0)
        target["views"] += metrics.get("views", 0)
        target["clicks"] += metrics.get("clicks", 0)
        target["sales"] += metrics.get("sales", 0)

    def _rank_dimension(self, grouped_stats, dimension_name):

        result = []

        for dimension_value, stats in grouped_stats.items():

            finalized = self._finalize_stats(stats)
            finalized[dimension_name] = dimension_value

            if dimension_name == "hook":
                finalized["creative_types"] = sorted(
                    stats.get("creative_types", set())
                )
                finalized["marketplaces"] = sorted(
                    stats.get("marketplaces", set())
                )

            result.append(finalized)

        return sorted(
            result,
            key=lambda item: (
                item.get("performance_score", 0),
                item.get("sales", 0),
                item.get("conversion_rate", 0),
                item.get("click_through_rate", 0),
                item.get("views", 0),
            ),
            reverse=True,
        )

    def _finalize_stats(self, stats):

        views = self._safe_int(stats.get("views"))
        clicks = self._safe_int(stats.get("clicks"))
        sales = self._safe_int(stats.get("sales"))
        records = self._safe_int(stats.get("records"))

        click_through_rate = self._rate(clicks, views)
        conversion_rate = self._rate(sales, clicks)
        view_to_sale_rate = self._rate(sales, views)
        sales_per_thousand_views = (
            (sales / views) * 1000
            if views > 0
            else 0.0
        )

        confidence = self._confidence(
            views=views,
            clicks=clicks,
            records=records,
        )

        performance_score = self._performance_score(
            click_through_rate=click_through_rate,
            conversion_rate=conversion_rate,
            sales=sales,
            confidence=confidence,
        )

        return {
            "records": records,
            "views": views,
            "clicks": clicks,
            "sales": sales,
            "click_through_rate": round(click_through_rate, 4),
            "conversion_rate": round(conversion_rate, 4),
            "view_to_sale_rate": round(view_to_sale_rate, 4),
            "sales_per_thousand_views": round(
                sales_per_thousand_views,
                4,
            ),
            "confidence": round(confidence, 4),
            "performance_score": round(performance_score, 2),
        }

    def _performance_score(
        self,
        click_through_rate,
        conversion_rate,
        sales,
        confidence,
    ):

        ctr_component = min(click_through_rate / 10.0, 1.0) * 30
        conversion_component = min(
            conversion_rate / 10.0,
            1.0,
        ) * 45
        sales_component = min(sales / 10.0, 1.0) * 15
        confidence_component = confidence * 10

        return min(
            ctr_component
            + conversion_component
            + sales_component
            + confidence_component,
            100.0,
        )

    def _confidence(self, views, clicks, records):

        view_confidence = min(views / 1000.0, 1.0)
        click_confidence = min(clicks / 100.0, 1.0)
        record_confidence = min(records / 10.0, 1.0)

        return (
            view_confidence * 0.5
            + click_confidence * 0.3
            + record_confidence * 0.2
        )

    def _marketplace_adjustment(self, marketplace_performance):

        score = float(
            marketplace_performance.get("performance_score", 0)
        )
        confidence = float(
            marketplace_performance.get("confidence", 0)
        )

        centered_score = score - 50.0
        adjustment = centered_score * 0.2 * confidence

        return round(
            max(-10.0, min(adjustment, 10.0)),
            2,
        )

    def _build_repeat_recommendations(self, hook_performance):

        recommendations = []

        for item in hook_performance:

            has_minimum_signal = (
                item.get("views", 0) >= 100
                or item.get("clicks", 0) >= 10
                or item.get("sales", 0) >= 2
            )

            if (
                has_minimum_signal
                and item.get("sales", 0) > 0
                and item.get("performance_score", 0) >= 40
            ):

                recommendations.append(
                    {
                        "hook": item.get("hook"),
                        "creative_types": item.get(
                            "creative_types",
                            [],
                        ),
                        "marketplaces": item.get(
                            "marketplaces",
                            [],
                        ),
                        "performance_score": item.get(
                            "performance_score",
                            0,
                        ),
                        "conversion_rate": item.get(
                            "conversion_rate",
                            0,
                        ),
                        "confidence": item.get("confidence", 0),
                        "action": "repeat_and_optimize",
                    }
                )

        return recommendations[:5]

    def _is_actionable(self, performance):

        if not performance:
            return False

        has_minimum_signal = (
            performance.get("views", 0) >= 100
            or performance.get("clicks", 0) >= 10
            or performance.get("sales", 0) >= 2
        )

        return (
            has_minimum_signal
            and performance.get("sales", 0) > 0
            and performance.get("performance_score", 0) >= 40
        )

    def _build_reason(
        self,
        best_hook,
        best_marketplace,
        best_creative_type,
        has_records=False,
    ):

        if not any(
            [
                best_hook,
                best_marketplace,
                best_creative_type,
            ]
        ):
            if has_records:
                return (
                    "Dados registrados, mas ainda sem sinal mínimo "
                    "para alterar a estratégia base"
                )

            return (
                "Sem dados de performance suficientes; "
                "manter estratégia base"
            )

        reasons = []

        if best_hook:
            reasons.append(
                "hook com maior score de performance"
            )

        if best_marketplace:
            reasons.append(
                "marketplace com melhor resposta observada"
            )

        if best_creative_type:
            reasons.append(
                "tipo criativo com melhor conversão agregada"
            )

        return "; ".join(reasons)

    def _rate(self, numerator, denominator):

        if denominator <= 0:
            return 0.0

        return (numerator / denominator) * 100

    def _safe_int(self, value):

        try:
            return max(int(value or 0), 0)
        except (TypeError, ValueError):
            return 0
