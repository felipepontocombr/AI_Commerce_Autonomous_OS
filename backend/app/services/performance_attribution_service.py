from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.repositories.performance_attribution_repository import (
    PerformanceAttributionRepository,
)


class PerformanceAttributionError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class AttributionCandidate:
    workflow: dict[str, Any] | None = None
    queue: dict[str, Any] | None = None
    execution: dict[str, Any] | None = None
    product: dict[str, Any] | None = None
    method: str = "unresolved"
    confidence: float = 0.0


class PerformanceAttributionService:
    """Resolve a marketplace event to the workflow that produced the creative.

    Explicit identifiers are preferred and cross-validated. When callers only
    provide an SKU, the newest compatible workflow is used with a lower
    confidence and an audit warning.
    """

    def __init__(self, repository=None):
        self.repository = repository or PerformanceAttributionRepository()

    def attribute(self, event: dict[str, Any]) -> dict[str, Any]:
        sku = event["sku"]
        marketplace = event["marketplace"]
        warnings: list[str] = []
        candidate = AttributionCandidate()

        explicit_execution_id = event.get("publication_execution_id")
        explicit_queue_id = event.get("publication_queue_id")
        explicit_run_id = event.get("workflow_run_id")

        if explicit_execution_id:
            candidate.execution = self.repository.execution_by_id(
                explicit_execution_id
            )
            if candidate.execution is None:
                self._raise(
                    "PUBLICATION_EXECUTION_NOT_FOUND",
                    "Publication execution informado não foi encontrado",
                )
            candidate.method = "explicit_publication_execution"
            candidate.confidence = 1.0

        if explicit_queue_id:
            candidate.queue = self.repository.queue_by_id(explicit_queue_id)
            if candidate.queue is None:
                self._raise(
                    "PUBLICATION_QUEUE_NOT_FOUND",
                    "Publication queue informado não foi encontrado",
                )
            if candidate.method == "unresolved":
                candidate.method = "explicit_publication_queue"
                candidate.confidence = 0.98

        if explicit_run_id:
            candidate.workflow = self.repository.workflow_by_run_id(
                explicit_run_id
            )
            if candidate.workflow is None:
                self._raise(
                    "WORKFLOW_RUN_NOT_FOUND",
                    "Workflow run informado não foi encontrado",
                )
            if candidate.method == "unresolved":
                candidate.method = "explicit_workflow_run"
                candidate.confidence = 0.95

        self._cross_validate_explicit(
            sku=sku,
            marketplace=marketplace,
            workflow=candidate.workflow,
            queue=candidate.queue,
            execution=candidate.execution,
        )

        self._expand_candidate(candidate, sku, marketplace)

        if candidate.method == "unresolved":
            candidate.execution = (
                self.repository.latest_execution_by_sku_marketplace(
                    sku,
                    marketplace,
                )
            )
            if candidate.execution:
                candidate.method = "latest_publication_execution"
                candidate.confidence = 0.85
                warnings.append(
                    "Atribuição inferida pela execução mais recente do SKU e marketplace"
                )
                self._expand_candidate(candidate, sku, marketplace)

        if candidate.method == "unresolved":
            candidate.workflow = self.repository.latest_workflow_by_sku(sku)
            if candidate.workflow:
                candidate.method = "latest_workflow_for_sku"
                candidate.confidence = 0.70
                warnings.append(
                    "Atribuição inferida pelo workflow mais recente do SKU"
                )
                self._expand_candidate(candidate, sku, marketplace)

        candidate.product = self.repository.product_by_sku(sku)
        if candidate.product is None:
            self._raise(
                "PRODUCT_NOT_FOUND",
                "SKU não existe na persistência de produtos",
            )

        self._cross_validate_resolved(
            sku=sku,
            marketplace=marketplace,
            candidate=candidate,
        )

        workflow_run_id = self._first_value(
            explicit_run_id,
            self._get(candidate.execution, "workflow_run_id"),
            self._get(candidate.queue, "workflow_run_id"),
            self._get(candidate.workflow, "run_id"),
        )
        publication_queue_id = self._first_value(
            explicit_queue_id,
            self._get(candidate.execution, "publication_queue_id"),
            self._get(candidate.queue, "id"),
        )
        publication_execution_id = self._first_value(
            explicit_execution_id,
            self._get(candidate.execution, "id"),
        )
        linked_versions = {
            int(value)
            for value in (
                self._get(candidate.execution, "product_version"),
                self._get(candidate.queue, "product_version"),
                self._get(candidate.workflow, "product_version"),
            )
            if value is not None
        }
        if len(linked_versions) > 1:
            self._raise(
                "ATTRIBUTION_PRODUCT_VERSION_CONFLICT",
                "Os registros atribuídos possuem versões de produto diferentes",
            )
        explicit_version = event.get("product_version")
        if (
            explicit_version is not None
            and linked_versions
            and int(explicit_version) not in linked_versions
        ):
            self._raise(
                "ATTRIBUTION_PRODUCT_VERSION_CONFLICT",
                "product_version informado diverge da publicação atribuída",
            )
        product_version = self._first_value(
            explicit_version,
            next(iter(linked_versions), None),
            self._get(candidate.product, "version"),
        )

        creative_type, hook, creative_warnings = self._resolve_creative(
            event,
            candidate,
        )
        warnings.extend(creative_warnings)
        if not creative_type or not hook:
            self._raise(
                "CREATIVE_ATTRIBUTION_INCOMPLETE",
                "Não foi possível resolver creative_type e hook para o evento",
            )

        if candidate.method == "unresolved":
            candidate.method = "product_and_explicit_creative"
            candidate.confidence = 0.45
            warnings.append(
                "Evento atribuído somente ao produto e aos dados criativos informados"
            )

        attribution_key = self._attribution_key(
            sku=sku,
            marketplace=marketplace,
            workflow_run_id=workflow_run_id,
            publication_queue_id=publication_queue_id,
            publication_execution_id=publication_execution_id,
            product_version=product_version,
        )

        return {
            **event,
            "workflow_run_id": workflow_run_id,
            "publication_queue_id": publication_queue_id,
            "publication_execution_id": publication_execution_id,
            "product_version": product_version,
            "creative_type": str(creative_type).strip().lower(),
            "hook": str(hook).strip(),
            "attribution_key": attribution_key,
            "attribution_method": candidate.method,
            "attribution_confidence": round(candidate.confidence, 4),
            "attribution_warnings": warnings,
        }

    def _expand_candidate(
        self,
        candidate: AttributionCandidate,
        sku: str,
        marketplace: str,
    ) -> None:
        if candidate.execution:
            if candidate.queue is None:
                candidate.queue = self.repository.queue_by_id(
                    candidate.execution.get("publication_queue_id")
                )
            if candidate.workflow is None:
                candidate.workflow = self.repository.workflow_by_run_id(
                    candidate.execution.get("workflow_run_id")
                )

        if candidate.queue and candidate.workflow is None:
            candidate.workflow = self.repository.workflow_by_run_id(
                candidate.queue.get("workflow_run_id")
            )

        if candidate.workflow and candidate.queue is None:
            candidate.queue = self.repository.queue_by_run_id(
                candidate.workflow.get("run_id")
            )

        if candidate.execution is None and candidate.queue:
            queue_id = candidate.queue.get("id")
            candidate.execution = (
                self.repository.latest_execution_by_queue_id(
                    queue_id,
                    marketplace=marketplace,
                )
            )

        if candidate.workflow is None and candidate.queue is None:
            latest_queue = self.repository.latest_queue_by_sku(sku)
            if latest_queue:
                candidate.queue = latest_queue
                candidate.workflow = self.repository.workflow_by_run_id(
                    latest_queue.get("workflow_run_id")
                )

    def _cross_validate_explicit(
        self,
        *,
        sku: str,
        marketplace: str,
        workflow: dict[str, Any] | None,
        queue: dict[str, Any] | None,
        execution: dict[str, Any] | None,
    ) -> None:
        for name, record in (
            ("workflow", workflow),
            ("queue", queue),
            ("execution", execution),
        ):
            if record and record.get("sku") != sku:
                self._raise(
                    "ATTRIBUTION_SKU_CONFLICT",
                    f"{name} informado pertence a outro SKU",
                )

        if execution and execution.get("marketplace") != marketplace:
            self._raise(
                "ATTRIBUTION_MARKETPLACE_CONFLICT",
                "Publication execution pertence a outro marketplace",
            )

        self._validate_identifier_consistency(workflow, queue, execution)

    def _cross_validate_resolved(
        self,
        *,
        sku: str,
        marketplace: str,
        candidate: AttributionCandidate,
    ) -> None:
        self._cross_validate_explicit(
            sku=sku,
            marketplace=marketplace,
            workflow=candidate.workflow,
            queue=candidate.queue,
            execution=candidate.execution,
        )

    def _validate_identifier_consistency(
        self,
        workflow: dict[str, Any] | None,
        queue: dict[str, Any] | None,
        execution: dict[str, Any] | None,
    ) -> None:
        run_ids = {
            value
            for value in (
                self._get(workflow, "run_id"),
                self._get(queue, "workflow_run_id"),
                self._get(execution, "workflow_run_id"),
            )
            if value
        }
        if len(run_ids) > 1:
            self._raise(
                "ATTRIBUTION_RUN_CONFLICT",
                "Os identificadores informados pertencem a workflows diferentes",
            )

        queue_ids = {
            value
            for value in (
                self._get(queue, "id"),
                self._get(execution, "publication_queue_id"),
            )
            if value
        }
        if len(queue_ids) > 1:
            self._raise(
                "ATTRIBUTION_QUEUE_CONFLICT",
                "Os identificadores informados pertencem a filas diferentes",
            )

    def _resolve_creative(
        self,
        event: dict[str, Any],
        candidate: AttributionCandidate,
    ) -> tuple[str | None, str | None, list[str]]:
        warnings: list[str] = []
        sources = [
            self._creative_from_execution(candidate.execution),
            self._creative_from_queue(candidate.queue),
            self._creative_from_workflow(candidate.workflow),
        ]
        authoritative_type = next(
            (source.get("creative_type") for source in sources if source.get("creative_type")),
            None,
        )
        authoritative_hook = next(
            (source.get("hook") for source in sources if source.get("hook")),
            None,
        )
        supplied_type = event.get("creative_type")
        supplied_hook = event.get("hook")

        if authoritative_type and supplied_type and (
            str(authoritative_type).strip().lower()
            != str(supplied_type).strip().lower()
        ):
            warnings.append(
                "creative_type recebido diverge do criativo publicado; valor publicado preservado"
            )
        if authoritative_hook and supplied_hook and (
            str(authoritative_hook).strip() != str(supplied_hook).strip()
        ):
            warnings.append(
                "hook recebido diverge do criativo publicado; valor publicado preservado"
            )

        creative_type = authoritative_type or supplied_type
        hook = authoritative_hook or supplied_hook
        return creative_type, hook, warnings

    @staticmethod
    def _creative_from_execution(record: dict[str, Any] | None) -> dict:
        if not record:
            return {}
        return record.get("creative_execution") or {}

    @staticmethod
    def _creative_from_queue(record: dict[str, Any] | None) -> dict:
        if not record:
            return {}
        metadata = record.get("metadata_json") or {}
        return metadata.get("creative_execution") or {}

    @staticmethod
    def _creative_from_workflow(record: dict[str, Any] | None) -> dict:
        if not record:
            return {}
        result = record.get("result_payload") or {}
        return result.get("creative_execution") or {}

    @staticmethod
    def _attribution_key(
        *,
        sku: str,
        marketplace: str,
        workflow_run_id: str | None,
        publication_queue_id: int | None,
        publication_execution_id: int | None,
        product_version: int | None,
    ) -> str:
        if publication_execution_id:
            return f"execution:{publication_execution_id}:{marketplace}"
        if publication_queue_id:
            return f"queue:{publication_queue_id}:{marketplace}"
        if workflow_run_id:
            return f"workflow:{workflow_run_id}:{marketplace}"
        return (
            f"product:{sku}:v{product_version or 'unknown'}:"
            f"marketplace:{marketplace}"
        )

    @staticmethod
    def _get(record: dict[str, Any] | None, field: str):
        return record.get(field) if record else None

    @staticmethod
    def _first_value(*values):
        return next((value for value in values if value is not None), None)

    @staticmethod
    def _raise(code: str, message: str) -> None:
        raise PerformanceAttributionError(code, message)
