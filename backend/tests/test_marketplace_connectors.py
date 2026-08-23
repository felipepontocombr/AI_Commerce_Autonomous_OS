import os
import tempfile
from pathlib import Path
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.creative_memory.creative_memory_repository import (
    CreativeMemoryRepository,
)
from app.database.migration_runner import run_database_migrations
from app.models.publication_queue import PublicationQueueModel
from app.repositories.marketplace_connector_repository import (
    MarketplaceConnectorRepository,
)
from app.repositories.performance_attribution_repository import (
    PerformanceAttributionRepository,
)
from app.repositories.performance_ingestion_repository import (
    PerformanceIngestionRepository,
)
from app.repositories.product_repository import ProductRepository
from app.repositories.workflow_execution_repository import (
    WorkflowExecutionRepository,
)
from app.schemas.marketplace_connector_schema import (
    MarketplaceConnectorAccountCreate,
)
from app.services.marketplace_connector_service import (
    MarketplaceConnectorService,
)
from app.services.marketplace_connector_service import MarketplaceSyncService
from app.services.performance_attribution_service import (
    PerformanceAttributionService,
)
from app.services.performance_ingestion_service import (
    PerformanceIngestionService,
)


class MarketplaceConnectorTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_directory.name) / "connectors.db"
        self.engine = create_engine(f"sqlite:///{database_path}")
        run_database_migrations(self.engine)
        self.session_factory = sessionmaker(bind=self.engine)

        ProductRepository(self.session_factory).upsert(
            {
                "sku": "CONN-001",
                "name": "Camera connector",
                "category": "Eletrônicos",
                "brand": "Generic",
                "cost": 100,
                "price": 250,
                "stock": 30,
                "margin": 60.0,
                "ai_status": "analyzed",
                "status": "active",
            }
        )
        WorkflowExecutionRepository(self.session_factory).create(
            {
                "run_id": "wf_conn_001",
                "request_hash": "hash-conn-001",
                "sku": "CONN-001",
                "product_version": 1,
                "status": "COMPLETED",
                "current_stage": "WAITING_SCHEDULE",
                "request_payload": {"sku": "CONN-001"},
                "result_payload": {
                    "creative_execution": {
                        "creative_type": "problem_solution",
                        "hook": "Connector hook",
                    }
                },
            }
        )
        db = self.session_factory()
        try:
            queue = PublicationQueueModel(
                sku="CONN-001",
                title="Camera connector Premium",
                status="WAITING_SCHEDULE",
                workflow_run_id="wf_conn_001",
                product_version=1,
                metadata_json={
                    "creative_execution": {
                        "creative_type": "problem_solution",
                        "hook": "Connector hook",
                    }
                },
            )
            db.add(queue)
            db.commit()
            db.refresh(queue)
            self.queue_id = queue.id
        finally:
            db.close()

        self.repository = MarketplaceConnectorRepository(
            self.session_factory
        )
        ingestion_service = PerformanceIngestionService(
            repository=PerformanceIngestionRepository(self.session_factory),
            attribution_service=PerformanceAttributionService(
                PerformanceAttributionRepository(self.session_factory)
            ),
            creative_repository=CreativeMemoryRepository(
                self.session_factory
            ),
        )
        self.connector_service = MarketplaceConnectorService(
            repository=self.repository
        )
        self.sync_service = MarketplaceSyncService(
            repository=self.repository,
            ingestion_service=ingestion_service,
            registry=self.connector_service.registry,
        )

    def tearDown(self):
        self.engine.dispose()
        self.temp_directory.cleanup()

    def _snapshot(self, event_id, **overrides):
        snapshot = {
            "external_event_id": event_id,
            "sku": "CONN-001",
            "metric_mode": "incremental",
            "views": 100,
            "clicks": 10,
            "sales": 1,
            "workflow_run_id": "wf_conn_001",
            "publication_queue_id": self.queue_id,
            "product_version": 1,
        }
        snapshot.update(overrides)
        return snapshot

    def _create_account(self, snapshots, **overrides):
        payload = {
            "marketplace": "mercado_livre",
            "display_name": "Conta de teste",
            "connector_type": "mock",
            "settings": {"mock_snapshots": snapshots},
            "sync_interval_minutes": 60,
            "rate_limit_requests": 60,
            "rate_limit_window_seconds": 60,
        }
        payload.update(overrides)
        return self.connector_service.create_account(payload)

    def test_rejects_raw_secrets_in_settings(self):
        with self.assertRaises(ValidationError):
            MarketplaceConnectorAccountCreate.model_validate(
                {
                    "marketplace": "mercado_livre",
                    "display_name": "Insegura",
                    "settings": {"access_token": "raw-secret"},
                }
            )

    def test_api_account_uses_reference_and_audits_missing_secret(self):
        os.environ.pop("MISSING_611_TEST_TOKEN", None)
        account = self.connector_service.create_account(
            {
                "marketplace": "mercado_livre",
                "display_name": "Conta API futura",
                "connector_type": "api",
                "credential_reference": "env://MISSING_611_TEST_TOKEN",
                "settings": {},
            }
        )

        result = self.sync_service.sync_account(account["account_id"])

        self.assertEqual(result["mode"], "failed")
        self.assertEqual(
            result["run"]["error_code"], "CREDENTIAL_NOT_AVAILABLE"
        )
        persisted = self.repository.get_account(account["account_id"])
        self.assertEqual(
            persisted["credential_reference"],
            "env://MISSING_611_TEST_TOKEN",
        )
        self.assertEqual(persisted["consecutive_failures"], 1)

    def test_account_and_cursor_remain_persistent(self):
        account = self._create_account([])
        new_repository = MarketplaceConnectorRepository(
            self.session_factory
        )
        loaded = new_repository.get_account(account["account_id"])
        cursor = new_repository.get_cursor(account["account_id"])

        self.assertEqual(loaded["marketplace"], "mercado_livre")
        self.assertEqual(cursor["cursor_state"], {})

    def test_dry_run_does_not_ingest_or_advance_cursor(self):
        account = self._create_account([self._snapshot("dry-run-1")])
        result = self.sync_service.sync_account(
            account["account_id"], dry_run=True
        )

        self.assertEqual(result["mode"], "dry_run")
        self.assertEqual(result["run"]["fetched_count"], 1)
        self.assertFalse(result["run"]["details"]["cursor_committed"])
        self.assertEqual(
            self.repository.get_cursor(account["account_id"])["cursor_state"],
            {},
        )
        self.assertEqual(
            len(CreativeMemoryRepository(self.session_factory).history(
                sku="CONN-001"
            )),
            0,
        )

    def test_sync_ingests_and_advances_cursor(self):
        account = self._create_account([self._snapshot("sync-1")])
        result = self.sync_service.sync_account(account["account_id"])

        self.assertEqual(result["mode"], "success")
        self.assertEqual(result["run"]["accepted_count"], 1)
        self.assertEqual(result["cursor"]["cursor_state"], {"offset": 1})
        records = CreativeMemoryRepository(self.session_factory).history(
            sku="CONN-001"
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["external_event_id"], "sync-1")

    def test_duplicate_snapshot_is_counted_without_duplicate_performance(self):
        snapshot = self._snapshot("same-event")
        account = self._create_account([snapshot, dict(snapshot)])

        first = self.sync_service.sync_account(
            account["account_id"], limit=1
        )
        second = self.sync_service.sync_account(
            account["account_id"], limit=1
        )

        self.assertEqual(first["run"]["accepted_count"], 1)
        self.assertEqual(second["run"]["duplicate_count"], 1)
        self.assertEqual(second["cursor"]["cursor_state"], {"offset": 2})
        records = CreativeMemoryRepository(self.session_factory).history(
            sku="CONN-001"
        )
        self.assertEqual(len(records), 1)

    def test_duplicate_connector_snapshot_keeps_stable_payload_hash(self):
        snapshot = self._snapshot("stable-connector-event", snapshot_version=1)
        account = self._create_account([snapshot, dict(snapshot)])

        first = self.sync_service.sync_account(
            account["account_id"], limit=1
        )
        second = self.sync_service.sync_account(
            account["account_id"], limit=1
        )

        first_ingestion_id = first["results"][0]["ingestion_id"]
        second_ingestion_id = second["results"][0]["ingestion_id"]
        first_record = PerformanceIngestionRepository(
            self.session_factory
        ).get(first_ingestion_id)
        second_record = PerformanceIngestionRepository(
            self.session_factory
        ).get(second_ingestion_id)

        self.assertEqual(first["run"]["accepted_count"], 1)
        self.assertEqual(second["run"]["duplicate_count"], 1)
        self.assertEqual(
            first_record["payload_hash"], second_record["payload_hash"]
        )
        self.assertIsNone(second_record["error_code"])
        self.assertIsNone(second_record["error_message"])
        self.assertEqual(
            second_record["duplicate_of_ingestion_id"],
            first_record["ingestion_id"],
        )

    def test_rejected_event_keeps_cursor_for_safe_retry(self):
        account = self._create_account(
            [self._snapshot("invalid-1", views=10, clicks=20)]
        )
        result = self.sync_service.sync_account(account["account_id"])

        self.assertEqual(result["mode"], "partial")
        self.assertEqual(result["run"]["rejected_count"], 1)
        self.assertFalse(result["run"]["details"]["cursor_committed"])
        self.assertEqual(result["cursor"]["cursor_state"], {})
        self.assertEqual(result["account"]["consecutive_failures"], 1)
        dead_letters = self.repository.list_dead_letters(
            account_id=account["account_id"], status="OPEN"
        )
        self.assertEqual(len(dead_letters), 1)
        self.assertEqual(
            dead_letters[0]["error_code"],
            "PERFORMANCE_VALIDATION_ERROR",
        )

    def test_dead_letter_retry_is_audited_with_backoff(self):
        account = self._create_account(
            [self._snapshot("dead-retry-1", views=10, clicks=20)]
        )
        self.sync_service.sync_account(account["account_id"])
        dead_letter = self.repository.list_dead_letters(
            account_id=account["account_id"], status="OPEN"
        )[0]

        retry = self.sync_service.retry_dead_letter(
            dead_letter["dead_letter_id"]
        )

        self.assertEqual(retry["mode"], "retry_failed")
        self.assertEqual(retry["dead_letter"]["retry_count"], 1)
        self.assertEqual(retry["dead_letter"]["status"], "OPEN")
        self.assertIsNotNone(retry["dead_letter"]["next_retry_at"])

    def test_local_rate_limit_is_audited(self):
        account = self._create_account(
            [self._snapshot("rate-1"), self._snapshot("rate-2")],
            rate_limit_requests=1,
            rate_limit_window_seconds=3600,
        )
        first = self.sync_service.sync_account(
            account["account_id"], limit=1
        )
        second = self.sync_service.sync_account(
            account["account_id"], limit=1
        )

        self.assertEqual(first["mode"], "success")
        self.assertEqual(second["mode"], "rate_limited")
        self.assertEqual(
            second["run"]["error_code"], "CONNECTOR_RATE_LIMITED"
        )


if __name__ == "__main__":
    unittest.main()
