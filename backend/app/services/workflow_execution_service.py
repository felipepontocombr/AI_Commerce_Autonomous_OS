import copy
import hashlib
import json
from datetime import datetime
from uuid import uuid4

from sqlalchemy.exc import IntegrityError

from app.repositories.workflow_execution_repository import (
    WorkflowExecutionRepository,
)


class IdempotencyConflictError(ValueError):
    pass


class WorkflowAlreadyRunningError(RuntimeError):
    pass


class WorkflowExecutionService:
    def __init__(self, repository=None):
        self.repository = repository or WorkflowExecutionRepository()

    def begin(self, product, idempotency_key=None):
        normalized_key = self._normalize_idempotency_key(idempotency_key)
        request_hash = self.request_hash(product)

        if normalized_key:
            existing = self.repository.get_by_idempotency_key(
                normalized_key
            )
            if existing:
                return self._resolve_existing(existing, request_hash)

        run_id = f"wf_{uuid4().hex}"
        record_data = {
            "run_id": run_id,
            "idempotency_key": normalized_key,
            "request_hash": request_hash,
            "sku": str(product.get("sku") or "UNKNOWN").strip()
            or "UNKNOWN",
            "status": "RUNNING",
            "current_stage": "ANALYZING",
            "request_payload": copy.deepcopy(product),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }

        try:
            record = self.repository.create(record_data)
        except IntegrityError:
            if not normalized_key:
                raise
            existing = self.repository.get_by_idempotency_key(
                normalized_key
            )
            if not existing:
                raise
            return self._resolve_existing(existing, request_hash)

        return {
            "mode": "new",
            "run": record,
            "request_hash": request_hash,
        }

    def progress(
        self,
        run_id,
        current_stage,
        product_version=None,
    ):
        return self.repository.update_progress(
            run_id,
            current_stage=current_stage,
            product_version=product_version,
        )

    def complete(self, run_id, result_payload, current_stage):
        return self.repository.complete(
            run_id,
            result_payload=copy.deepcopy(result_payload),
            current_stage=current_stage,
        )

    def fail(self, run_id, result_payload, current_stage, error_message):
        return self.repository.fail(
            run_id,
            result_payload=copy.deepcopy(result_payload),
            current_stage=current_stage,
            error_message=str(error_message),
        )

    def get(self, run_id):
        return self.repository.get_by_run_id(run_id)

    def history(self, sku=None, status=None, limit=500):
        return self.repository.history(
            sku=sku,
            status=status,
            limit=limit,
        )

    @staticmethod
    def request_hash(payload):
        canonical = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @staticmethod
    def replay_result(record):
        result = copy.deepcopy(record.get("result_payload") or {})
        workflow_run = result.setdefault("workflow_run", {})
        workflow_run.update(
            {
                "run_id": record["run_id"],
                "idempotency_key": record.get("idempotency_key"),
                "idempotent_replay": True,
                "execution_status": record.get("status"),
            }
        )
        return result

    def _resolve_existing(self, existing, request_hash):
        if existing["request_hash"] != request_hash:
            raise IdempotencyConflictError(
                "A chave de idempotência já foi usada com outro payload"
            )

        if existing["status"] == "RUNNING":
            raise WorkflowAlreadyRunningError(
                "Já existe uma execução em andamento para esta chave de "
                "idempotência"
            )

        return {
            "mode": "replay",
            "run": existing,
            "result": self.replay_result(existing),
            "request_hash": request_hash,
        }

    @staticmethod
    def _normalize_idempotency_key(value):
        if value is None:
            return None
        normalized = str(value).strip()
        if not normalized:
            return None
        if len(normalized) > 128:
            raise ValueError(
                "X-Idempotency-Key deve possuir no máximo 128 caracteres"
            )
        return normalized
