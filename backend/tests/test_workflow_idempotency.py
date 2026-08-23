import os
import tempfile
from pathlib import Path
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.migration_runner import run_database_migrations
from app.repositories.workflow_execution_repository import (
    WorkflowExecutionRepository,
)
from app.services.workflow_execution_service import IdempotencyConflictError
from app.services.workflow_execution_service import WorkflowExecutionService


class WorkflowIdempotencyTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_directory.name) / "workflow.db"
        self.engine = create_engine(f"sqlite:///{database_path}")
        run_database_migrations(self.engine)
        session_factory = sessionmaker(bind=self.engine)
        repository = WorkflowExecutionRepository(
            session_factory=session_factory
        )
        self.service = WorkflowExecutionService(repository=repository)
        self.payload = {
            "sku": "IDEMP-001",
            "name": "Camera",
            "category": "Eletrônicos",
            "price": 299,
        }

    def tearDown(self):
        self.engine.dispose()
        self.temp_directory.cleanup()

    def test_completed_key_replays_same_result_without_new_run(self):
        first = self.service.begin(
            self.payload,
            idempotency_key="request-001",
        )
        self.service.complete(
            first["run"]["run_id"],
            {"status": "workflow_waiting", "workflow_run": {}},
            "WAITING_SCHEDULE",
        )

        replay = self.service.begin(
            self.payload,
            idempotency_key="request-001",
        )

        self.assertEqual(replay["mode"], "replay")
        self.assertEqual(
            replay["run"]["run_id"],
            first["run"]["run_id"],
        )
        self.assertTrue(
            replay["result"]["workflow_run"]["idempotent_replay"]
        )

    def test_same_key_with_different_payload_is_rejected(self):
        first = self.service.begin(
            self.payload,
            idempotency_key="request-002",
        )
        self.service.complete(
            first["run"]["run_id"],
            {"status": "workflow_waiting", "workflow_run": {}},
            "WAITING_SCHEDULE",
        )

        changed_payload = {**self.payload, "price": 399}
        with self.assertRaises(IdempotencyConflictError):
            self.service.begin(
                changed_payload,
                idempotency_key="request-002",
            )

    def test_calls_without_key_create_independent_runs(self):
        first = self.service.begin(self.payload)
        second = self.service.begin(self.payload)
        self.assertNotEqual(
            first["run"]["run_id"],
            second["run"]["run_id"],
        )


if __name__ == "__main__":
    unittest.main()
