from __future__ import annotations

import hashlib
import json
from datetime import datetime
from datetime import timezone
from typing import Any
from uuid import uuid4

from pydantic import ValidationError

from app.creative_memory.creative_learning_engine import CreativeLearningEngine
from app.creative_memory.creative_memory_repository import CreativeMemoryRepository
from app.repositories.performance_ingestion_repository import (
    PerformanceIngestionRepository,
)
from app.schemas.performance_ingestion_schema import (
    PerformanceIngestionEventCreate,
)
from app.services.performance_attribution_service import (
    PerformanceAttributionError,
)
from app.services.performance_attribution_service import (
    PerformanceAttributionService,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class PerformanceIngestionService:
    def __init__(
        self,
        repository=None,
        attribution_service=None,
        creative_repository=None,
        learning_engine=None,
    ):
        self.repository = repository or PerformanceIngestionRepository()
        self.attribution_service = (
            attribution_service or PerformanceAttributionService()
        )
        self.creative_repository = (
            creative_repository or CreativeMemoryRepository()
        )
        self.learning_engine = learning_engine or CreativeLearningEngine()

    def ingest(self, payload: dict[str, Any]) -> dict[str, Any]:
        raw_payload = self._json_safe(payload)
        try:
            event_model = PerformanceIngestionEventCreate.model_validate(payload)
        except ValidationError as error:
            return self._reject_validation(raw_payload, error)

        event = event_model.model_dump(mode="json")
        event = self._normalize_event(event)
        identifiers = self._identifiers(event)
        history_data = self._base_history(event, raw_payload, identifiers)

        registry = self.repository.get_registry(identifiers["event_key"])
        if registry:
            return self._with_learning(
                self.repository.create_duplicate(history_data),
                event.get("sku"),
            )

        try:
            attributed = self.attribution_service.attribute(event)
            history_data.update(self._attribution_history(attributed))
            metrics = self._calculate_metrics(attributed)
            history_data.update(metrics["history"])
            performance_data = self._performance_data(
                history_data,
                metrics["has_change"],
            )
            result = self.repository.accept(history_data, performance_data)
            return self._with_learning(result, attributed["sku"])
        except PerformanceAttributionError as error:
            result = self.repository.create_rejected(
                history_data,
                error.code,
                error.message,
            )
            return result
        except ValueError as error:
            code = getattr(error, "code", "PERFORMANCE_VALIDATION_ERROR")
            result = self.repository.create_rejected(
                history_data,
                code,
                str(error),
            )
            return result

    def ingest_batch(self, events: list[dict[str, Any]]) -> dict[str, Any]:
        results = [self.ingest(event) for event in events]
        counts = {"accepted": 0, "duplicate": 0, "rejected": 0}
        for result in results:
            counts[result["mode"]] += 1
        return {
            "status": "completed",
            "total": len(results),
            **counts,
            "results": results,
        }

    def history(self, **filters):
        return self.repository.history(**filters)

    def get(self, ingestion_id):
        return self.repository.get(ingestion_id)

    def summary(self):
        return self.repository.summary()

    def _calculate_metrics(self, event: dict[str, Any]) -> dict[str, Any]:
        views = int(event.get("views") or 0)
        clicks = int(event.get("clicks") or 0)
        sales = int(event.get("sales") or 0)

        self._validate_metric_relationships(views, clicks, sales, prefix="")
        self._validate_window(event)

        delta_views = views
        delta_clicks = clicks
        delta_sales = sales

        if event["metric_mode"] == "cumulative":
            if event.get("snapshot_version") is None:
                error = ValueError(
                    "snapshot_version é obrigatório para métricas cumulativas"
                )
                error.code = "SNAPSHOT_VERSION_REQUIRED"
                raise error
            previous = self.repository.latest_cumulative_snapshot(
                event["source"],
                event.get("source_account"),
                event["marketplace"],
                event["attribution_key"],
            )
            if previous:
                self._validate_snapshot_order(event, previous)
                delta_views = views - int(previous.get("views") or 0)
                delta_clicks = clicks - int(previous.get("clicks") or 0)
                delta_sales = sales - int(previous.get("sales") or 0)
                if min(delta_views, delta_clicks, delta_sales) < 0:
                    error = ValueError(
                        "Contadores cumulativos não podem regredir em relação ao snapshot anterior"
                    )
                    error.code = "CUMULATIVE_COUNTER_REGRESSION"
                    raise error

        self._validate_metric_relationships(
            delta_views,
            delta_clicks,
            delta_sales,
            prefix="Delta ",
        )
        conversion_rate = (
            (delta_sales / delta_clicks) * 100
            if delta_clicks > 0
            else 0.0
        )
        return {
            "has_change": any((delta_views, delta_clicks, delta_sales)),
            "history": {
                "views": views,
                "clicks": clicks,
                "sales": sales,
                "delta_views": delta_views,
                "delta_clicks": delta_clicks,
                "delta_sales": delta_sales,
                "conversion_rate": round(conversion_rate, 4),
            },
        }

    def _performance_data(
        self,
        history_data: dict[str, Any],
        has_change: bool,
    ) -> dict[str, Any] | None:
        if not has_change:
            return None
        return {
            "sku": history_data["sku"],
            "marketplace": history_data["marketplace"],
            "creative_type": history_data["creative_type"],
            "hook": history_data["hook"],
            "views": history_data["delta_views"],
            "clicks": history_data["delta_clicks"],
            "sales": history_data["delta_sales"],
            "conversion_rate": history_data["conversion_rate"],
            "workflow_run_id": history_data.get("workflow_run_id"),
            "publication_queue_id": history_data.get("publication_queue_id"),
            "publication_execution_id": history_data.get(
                "publication_execution_id"
            ),
            "product_version": history_data.get("product_version"),
            "ingestion_id": history_data["ingestion_id"],
            "external_event_id": history_data.get("external_event_id"),
            "source": history_data.get("source"),
            "metric_mode": history_data.get("metric_mode"),
            "event_occurred_at": history_data.get("event_occurred_at"),
            "created_at": utc_now(),
        }

    def _with_learning(self, result: dict[str, Any], sku: str | None):
        if result["mode"] == "rejected" or not sku:
            return result
        records = self.creative_repository.history(sku=sku, limit=5000)
        result["learning"] = self.learning_engine.analyze(
            records,
            scope=f"sku:{sku}",
        )
        return result

    def _reject_validation(
        self,
        raw_payload: dict[str, Any],
        error: ValidationError,
    ) -> dict[str, Any]:
        event = self._best_effort_event(raw_payload)
        identifiers = self._identifiers(event)
        history = self._base_history(event, raw_payload, identifiers)
        message = "; ".join(
            f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
            for item in error.errors()
        )
        return self.repository.create_rejected(
            history,
            "SCHEMA_VALIDATION_ERROR",
            message,
        )

    def _normalize_event(self, event: dict[str, Any]) -> dict[str, Any]:
        event["external_event_id"] = str(event["external_event_id"]).strip()
        event["source"] = str(event["source"]).strip().lower()
        event["source_account"] = self._optional_text(
            event.get("source_account")
        )
        event["marketplace"] = str(event["marketplace"]).strip().lower()
        event["sku"] = str(event["sku"]).strip()
        event["creative_type"] = self._optional_text(
            event.get("creative_type"), lower=True
        )
        event["hook"] = self._optional_text(event.get("hook"))
        return event

    def _identifiers(self, event: dict[str, Any]) -> dict[str, str]:
        source = str(event.get("source") or "unknown").strip().lower()
        account = str(event.get("source_account") or "default").strip()
        marketplace = str(event.get("marketplace") or "unknown").strip().lower()
        external_id = str(event.get("external_event_id") or "missing").strip()
        canonical_event = "|".join(
            (source, account, marketplace, external_id)
        )
        event_key = hashlib.sha256(canonical_event.encode("utf-8")).hexdigest()
        payload_hash = hashlib.sha256(
            self._canonical_json(event).encode("utf-8")
        ).hexdigest()
        return {
            "ingestion_id": f"ing_{uuid4().hex}",
            "event_key": event_key,
            "payload_hash": payload_hash,
        }

    def _base_history(
        self,
        event: dict[str, Any],
        raw_payload: dict[str, Any],
        identifiers: dict[str, str],
    ) -> dict[str, Any]:
        return {
            **identifiers,
            "external_event_id": event.get("external_event_id"),
            "source": event.get("source"),
            "source_account": event.get("source_account"),
            "marketplace": event.get("marketplace"),
            "metric_mode": event.get("metric_mode"),
            "sku": event.get("sku"),
            "workflow_run_id": event.get("workflow_run_id"),
            "publication_queue_id": event.get("publication_queue_id"),
            "publication_execution_id": event.get(
                "publication_execution_id"
            ),
            "product_version": event.get("product_version"),
            "creative_type": event.get("creative_type"),
            "hook": event.get("hook"),
            "snapshot_version": event.get("snapshot_version"),
            "collection_window_start": self._to_datetime(
                event.get("collection_window_start")
            ),
            "collection_window_end": self._to_datetime(
                event.get("collection_window_end")
            ),
            "event_occurred_at": self._to_datetime(
                event.get("event_occurred_at")
            ),
            "raw_payload": raw_payload,
            "metadata_json": event.get("metadata") or {},
        }

    @staticmethod
    def _attribution_history(event: dict[str, Any]) -> dict[str, Any]:
        return {
            "sku": event.get("sku"),
            "workflow_run_id": event.get("workflow_run_id"),
            "publication_queue_id": event.get("publication_queue_id"),
            "publication_execution_id": event.get(
                "publication_execution_id"
            ),
            "product_version": event.get("product_version"),
            "creative_type": event.get("creative_type"),
            "hook": event.get("hook"),
            "attribution_key": event.get("attribution_key"),
            "attribution_method": event.get("attribution_method"),
            "attribution_confidence": event.get("attribution_confidence"),
            "attribution_warnings": event.get("attribution_warnings") or [],
        }

    @staticmethod
    def _validate_metric_relationships(
        views: int,
        clicks: int,
        sales: int,
        prefix: str,
    ) -> None:
        if min(views, clicks, sales) < 0:
            raise ValueError(f"{prefix}métricas não podem ser negativas")
        if clicks > views:
            raise ValueError(f"{prefix}clicks não pode ser maior que views")
        if sales > clicks:
            raise ValueError(f"{prefix}sales não pode ser maior que clicks")

    @staticmethod
    def _validate_window(event: dict[str, Any]) -> None:
        start = event.get("collection_window_start")
        end = event.get("collection_window_end")
        if start and end:
            start_dt = PerformanceIngestionService._to_datetime(start)
            end_dt = PerformanceIngestionService._to_datetime(end)
            if start_dt > end_dt:
                error = ValueError(
                    "collection_window_start não pode ser posterior ao fim"
                )
                error.code = "INVALID_COLLECTION_WINDOW"
                raise error

    @staticmethod
    def _validate_snapshot_order(
        event: dict[str, Any],
        previous: dict[str, Any],
    ) -> None:
        current_version = event.get("snapshot_version")
        previous_version = previous.get("snapshot_version")
        if (
            current_version is not None
            and previous_version is not None
            and int(current_version) <= int(previous_version)
        ):
            error = ValueError(
                "Snapshot cumulativo deve possuir versão maior que o anterior"
            )
            error.code = "STALE_CUMULATIVE_SNAPSHOT"
            raise error

    @staticmethod
    def _best_effort_event(raw: dict[str, Any]) -> dict[str, Any]:
        return {
            "external_event_id": raw.get("external_event_id"),
            "source": str(raw.get("source") or "invalid_payload").lower(),
            "source_account": raw.get("source_account"),
            "marketplace": str(raw.get("marketplace") or "unknown").lower(),
            "metric_mode": raw.get("metric_mode"),
            "sku": raw.get("sku"),
            "workflow_run_id": raw.get("workflow_run_id"),
            "publication_queue_id": raw.get("publication_queue_id"),
            "publication_execution_id": raw.get("publication_execution_id"),
            "product_version": raw.get("product_version"),
            "creative_type": raw.get("creative_type"),
            "hook": raw.get("hook"),
            "views": raw.get("views"),
            "clicks": raw.get("clicks"),
            "sales": raw.get("sales"),
            "snapshot_version": raw.get("snapshot_version"),
            "collection_window_start": raw.get("collection_window_start"),
            "collection_window_end": raw.get("collection_window_end"),
            "event_occurred_at": raw.get("event_occurred_at"),
            "metadata": raw.get("metadata") or {},
        }

    @staticmethod
    def _optional_text(value, lower=False):
        if value is None:
            return None
        text = str(value).strip()
        if not text:
            return None
        return text.lower() if lower else text

    @staticmethod
    def _to_datetime(value):
        if value is None or isinstance(value, datetime):
            return value
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(
            tzinfo=None
        )

    @staticmethod
    def _json_safe(value):
        return json.loads(
            json.dumps(value, ensure_ascii=False, default=str)
        )

    @staticmethod
    def _canonical_json(value):
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )
