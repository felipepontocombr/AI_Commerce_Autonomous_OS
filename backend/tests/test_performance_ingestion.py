import os
import tempfile
from pathlib import Path
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.collectors.mock_performance_collector import MockPerformanceCollector
from app.creative_memory.creative_memory_repository import (
    CreativeMemoryRepository,
)
from app.database.migration_runner import run_database_migrations
from app.repositories.performance_attribution_repository import (
    PerformanceAttributionRepository,
)
from app.repositories.performance_ingestion_repository import (
    PerformanceIngestionRepository,
)
from app.repositories.product_repository import ProductRepository
from app.repositories.publication_repository import PublicationRepository
from app.repositories.workflow_execution_repository import (
    WorkflowExecutionRepository,
)
from app.services.performance_attribution_service import (
    PerformanceAttributionService,
)
from app.services.performance_ingestion_service import (
    PerformanceIngestionService,
)


class PerformanceIngestionTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_directory.name) / "ingestion.db"
        self.engine = create_engine(f"sqlite:///{database_path}")
        run_database_migrations(self.engine)
        self.session_factory = sessionmaker(bind=self.engine)

        product_repository = ProductRepository(self.session_factory)
        product_repository.upsert(
            {
                "sku": "ATTR-001",
                "name": "Camera atribuída",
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

        workflow_repository = WorkflowExecutionRepository(
            self.session_factory
        )
        workflow_repository.create(
            {
                "run_id": "wf_attr_001",
                "request_hash": "hash-001",
                "sku": "ATTR-001",
                "product_version": 1,
                "status": "COMPLETED",
                "current_stage": "WAITING_SCHEDULE",
                "request_payload": {"sku": "ATTR-001"},
                "result_payload": {
                    "creative_execution": {
                        "creative_type": "problem_solution",
                        "hook": "Proteja sua casa agora",
                    }
                },
            }
        )

        publication_repository = PublicationRepository()
        publication_repository.create = self._publication_create_with_factory
        self.queue = publication_repository.create(
            {
                "sku": "ATTR-001",
                "title": "Camera atribuída Premium",
                "status": "WAITING_SCHEDULE",
                "workflow_run_id": "wf_attr_001",
                "product_version": 1,
                "creative_execution": {
                    "creative_type": "problem_solution",
                    "hook": "Proteja sua casa agora",
                },
            }
        )

        ingestion_repository = PerformanceIngestionRepository(
            self.session_factory
        )
        attribution_repository = PerformanceAttributionRepository(
            self.session_factory
        )
        creative_repository = CreativeMemoryRepository(self.session_factory)
        self.service = PerformanceIngestionService(
            repository=ingestion_repository,
            attribution_service=PerformanceAttributionService(
                attribution_repository
            ),
            creative_repository=creative_repository,
        )
        self.creative_repository = creative_repository

    def tearDown(self):
        self.engine.dispose()
        self.temp_directory.cleanup()

    def _publication_create_with_factory(self, item):
        from app.models.publication_queue import PublicationQueueModel
        from app.repositories.publication_repository import PublicationRepository

        db = self.session_factory()
        try:
            record = PublicationQueueModel(
                sku=item["sku"],
                title=item["title"],
                status=item["status"],
                workflow_run_id=item["workflow_run_id"],
                product_version=item["product_version"],
                metadata_json=item,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return PublicationRepository.to_dict(record)
        finally:
            db.close()

    def _event(self, external_event_id, **overrides):
        event = {
            "external_event_id": external_event_id,
            "source": "marketplace_api",
            "source_account": "seller-001",
            "marketplace": "mercado_livre",
            "metric_mode": "incremental",
            "sku": "ATTR-001",
            "workflow_run_id": "wf_attr_001",
            "publication_queue_id": self.queue["id"],
            "views": 1000,
            "clicks": 100,
            "sales": 10,
        }
        event.update(overrides)
        return event

    def test_accepts_and_attributes_event_to_creative_memory(self):
        result = self.service.ingest(self._event("evt-001"))

        self.assertEqual(result["mode"], "accepted")
        self.assertEqual(
            result["ingestion"]["workflow_run_id"],
            "wf_attr_001",
        )
        self.assertEqual(
            result["ingestion"]["publication_queue_id"],
            self.queue["id"],
        )
        self.assertEqual(
            result["performance"]["hook"],
            "Proteja sua casa agora",
        )
        records = self.creative_repository.history(sku="ATTR-001")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["ingestion_id"], result["ingestion"]["ingestion_id"])

    def test_same_external_event_is_deduplicated(self):
        first = self.service.ingest(self._event("evt-duplicate"))
        second = self.service.ingest(self._event("evt-duplicate"))

        self.assertEqual(first["mode"], "accepted")
        self.assertEqual(second["mode"], "duplicate")
        self.assertEqual(
            second["ingestion"]["duplicate_of_ingestion_id"],
            first["ingestion"]["ingestion_id"],
        )
        self.assertEqual(len(self.creative_repository.history(sku="ATTR-001")), 1)


    def test_mock_collector_retry_keeps_stable_payload_hash(self):
        collector = MockPerformanceCollector()
        request = {
            "sku": "ATTR-001",
            "marketplace": "mercado_livre",
            "views": 1000,
            "clicks": 100,
            "sales": 10,
            "metric_mode": "cumulative",
            "snapshot_version": 1,
            "external_event_id": "mock-stable-retry",
            "source_account": "seller-001",
            "workflow_run_id": "wf_attr_001",
            "publication_queue_id": self.queue["id"],
            "product_version": 1,
            "metadata": {"phase": "stable-retry"},
        }

        first_event = collector.build_event(dict(request))
        second_event = collector.build_event(dict(request))

        self.assertEqual(first_event, second_event)
        self.assertIsNone(first_event["event_occurred_at"])

        first = self.service.ingest(first_event)
        second = self.service.ingest(second_event)

        self.assertEqual(first["mode"], "accepted")
        self.assertEqual(second["mode"], "duplicate")
        self.assertIsNone(second["ingestion"]["error_code"])
        self.assertIsNone(second["ingestion"]["error_message"])
        self.assertEqual(
            first["ingestion"]["payload_hash"],
            second["ingestion"]["payload_hash"],
        )

    def test_cumulative_snapshots_write_only_deltas(self):
        first = self.service.ingest(
            self._event(
                "snapshot-1",
                metric_mode="cumulative",
                snapshot_version=1,
                views=1000,
                clicks=100,
                sales=10,
            )
        )
        second = self.service.ingest(
            self._event(
                "snapshot-2",
                metric_mode="cumulative",
                snapshot_version=2,
                views=1500,
                clicks=140,
                sales=14,
            )
        )

        self.assertEqual(first["performance"]["views"], 1000)
        self.assertEqual(second["ingestion"]["delta_views"], 500)
        self.assertEqual(second["performance"]["clicks"], 40)
        self.assertEqual(second["performance"]["sales"], 4)

    def test_rejects_cumulative_counter_regression(self):
        self.service.ingest(
            self._event(
                "regression-1",
                metric_mode="cumulative",
                snapshot_version=1,
                views=1000,
                clicks=100,
                sales=10,
            )
        )
        result = self.service.ingest(
            self._event(
                "regression-2",
                metric_mode="cumulative",
                snapshot_version=2,
                views=900,
                clicks=90,
                sales=9,
            )
        )

        self.assertEqual(result["mode"], "rejected")
        self.assertEqual(
            result["ingestion"]["error_code"],
            "CUMULATIVE_COUNTER_REGRESSION",
        )
        self.assertEqual(len(self.creative_repository.history(sku="ATTR-001")), 1)

    def test_rejects_attribution_to_unknown_workflow(self):
        result = self.service.ingest(
            self._event(
                "unknown-workflow",
                workflow_run_id="wf_missing",
                publication_queue_id=None,
            )
        )
        self.assertEqual(result["mode"], "rejected")
        self.assertEqual(
            result["ingestion"]["error_code"],
            "WORKFLOW_RUN_NOT_FOUND",
        )


if __name__ == "__main__":
    unittest.main()
