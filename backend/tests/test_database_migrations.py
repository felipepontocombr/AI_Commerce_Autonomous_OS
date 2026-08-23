import os
import tempfile
from pathlib import Path
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from alembic import command

from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import Float
from sqlalchemy import Integer
from sqlalchemy import JSON
from sqlalchemy import MetaData
from sqlalchemy import String
from sqlalchemy import Table
from sqlalchemy import Text
from sqlalchemy import create_engine
from sqlalchemy import inspect
from sqlalchemy import text

from app.database.migration_runner import DatabaseMigrationSafetyError
from app.database.migration_runner import _build_alembic_config
from app.database.migration_runner import HEAD_REVISION
from app.database.migration_runner import run_database_migrations


class DatabaseMigrationTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_directory.name) / "migration_test.db"
        self.engine = create_engine(f"sqlite:///{database_path}")

    def tearDown(self):
        self.engine.dispose()
        self.temp_directory.cleanup()

    def _create_revision_0001_schema(self):
        metadata = MetaData()
        Table(
            "publication_queue",
            metadata,
            Column("id", Integer, primary_key=True),
            Column("sku", String, nullable=False),
            Column("title", String, nullable=False),
            Column("status", String),
            Column("priority", Integer),
            Column("queue_position", Integer),
            Column("delay_minutes", Integer),
            Column("scheduled_at", DateTime),
            Column("metadata_json", JSON),
        )
        Table(
            "publication_execution_history",
            metadata,
            Column("id", Integer, primary_key=True),
            Column("sku", String, nullable=False),
            Column("marketplace", String, nullable=False),
            Column("status", String, nullable=False),
            Column("execution_time", DateTime),
            Column("result_json", JSON),
        )
        Table(
            "ai_decision_history",
            metadata,
            Column("id", Integer, primary_key=True),
            Column("sku", String, nullable=False),
            Column("decision_type", String, nullable=False),
            Column("source", String, nullable=False),
            Column("decision_data", JSON),
            Column("reason", String),
            Column("created_at", DateTime),
        )
        metadata.create_all(self.engine)

    def _create_revision_0002_schema(self):
        self._create_revision_0001_schema()
        metadata = MetaData()
        Table(
            "creative_performance_history",
            metadata,
            Column("id", Integer, primary_key=True),
            Column("sku", String, nullable=False),
            Column("marketplace", String, nullable=False),
            Column("creative_type", String, nullable=False),
            Column("hook", Text, nullable=False),
            Column("views", Integer, nullable=False),
            Column("clicks", Integer, nullable=False),
            Column("sales", Integer, nullable=False),
            Column("conversion_rate", Float, nullable=False),
            Column("created_at", DateTime, nullable=False),
        )
        Table(
            "alembic_version",
            metadata,
            Column("version_num", String(32), primary_key=True),
        )
        metadata.create_all(self.engine)
        with self.engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO alembic_version (version_num) "
                    "VALUES ('0002_creative_memory')"
                )
            )

    def test_creates_complete_schema_on_fresh_database(self):
        result = run_database_migrations(self.engine)
        tables = set(inspect(self.engine).get_table_names())

        self.assertEqual(result["revision"], HEAD_REVISION)
        self.assertEqual(result["action"], "created_fresh_schema")
        self.assertTrue(
            {
                "ai_decision_history",
                "publication_execution_history",
                "publication_queue",
                "creative_performance_history",
                "products",
                "workflow_execution_history",
                "performance_ingestion_history",
                "performance_event_registry",
                "marketplace_connector_accounts",
                "marketplace_sync_cursors",
                "marketplace_sync_runs",
                "marketplace_sync_dead_letters",
                "runtime_secret_records",
                "marketplace_oauth_sessions",
                "marketplace_listing_mappings",
                "alembic_version",
            }.issubset(tables)
        )

    def test_adopts_existing_core_schema_without_losing_data(self):
        self._create_revision_0001_schema()
        with self.engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO publication_queue "
                    "(sku, title, status, priority) "
                    "VALUES ('SAFE-001', 'Existing product', 'scheduled', 5)"
                )
            )

        result = run_database_migrations(self.engine)
        with self.engine.connect() as connection:
            existing_row = connection.execute(
                text(
                    "SELECT sku, title FROM publication_queue "
                    "WHERE sku = 'SAFE-001'"
                )
            ).one()

        self.assertEqual(
            result["action"],
            "adopted_core_schema_and_completed_additive_upgrades",
        )
        self.assertEqual(existing_row.sku, "SAFE-001")
        self.assertEqual(existing_row.title, "Existing product")
        self.assertTrue(inspect(self.engine).has_table("products"))

    def test_upgrades_revision_0002_without_losing_data(self):
        self._create_revision_0002_schema()
        with self.engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO creative_performance_history "
                    "(sku, marketplace, creative_type, hook, views, clicks, "
                    "sales, conversion_rate, created_at) VALUES "
                    "('KEEP-001', 'amazon', 'explanation', 'Keep me', "
                    "100, 10, 2, 20, CURRENT_TIMESTAMP)"
                )
            )

        result = run_database_migrations(self.engine)
        with self.engine.connect() as connection:
            count = connection.execute(
                text(
                    "SELECT COUNT(*) FROM creative_performance_history "
                    "WHERE sku = 'KEEP-001'"
                )
            ).scalar_one()

        self.assertEqual(result["revision"], HEAD_REVISION)
        self.assertEqual(count, 1)
        self.assertTrue(inspect(self.engine).has_table("products"))
        queue_columns = {
            column["name"]
            for column in inspect(self.engine).get_columns(
                "publication_queue"
            )
        }
        self.assertIn("workflow_run_id", queue_columns)
        creative_columns = {
            column["name"]
            for column in inspect(self.engine).get_columns(
                "creative_performance_history"
            )
        }
        self.assertIn("ingestion_id", creative_columns)
        self.assertTrue(
            inspect(self.engine).has_table("performance_ingestion_history")
        )


    def test_upgrades_revision_0003_without_losing_data(self):
        with self.engine.connect() as connection:
            config = _build_alembic_config(connection)
            command.upgrade(config, "0003_product_persistence")
            connection.commit()

        with self.engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO products "
                    "(sku, name, category, brand, cost, price, stock, margin, "
                    "ai_status, status, version, created_at, updated_at) VALUES "
                    "('KEEP-003', 'Persisted product', 'security', 'Generic', "
                    "10, 25, 5, 60, 'analyzed', 'active', 2, "
                    "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO creative_performance_history "
                    "(sku, marketplace, creative_type, hook, views, clicks, "
                    "sales, conversion_rate, created_at) VALUES "
                    "('KEEP-003', 'mercado_livre', 'problem_solution', "
                    "'Preserve this', 100, 10, 2, 20, CURRENT_TIMESTAMP)"
                )
            )

        result = run_database_migrations(self.engine)
        inspector = inspect(self.engine)
        with self.engine.connect() as connection:
            product_count = connection.execute(
                text("SELECT COUNT(*) FROM products WHERE sku = 'KEEP-003'")
            ).scalar_one()
            creative_count = connection.execute(
                text(
                    "SELECT COUNT(*) FROM creative_performance_history "
                    "WHERE sku = 'KEEP-003'"
                )
            ).scalar_one()

        creative_columns = {
            column["name"]
            for column in inspector.get_columns(
                "creative_performance_history"
            )
        }
        self.assertEqual(result["revision"], HEAD_REVISION)
        self.assertEqual(product_count, 1)
        self.assertEqual(creative_count, 1)
        self.assertIn("ingestion_id", creative_columns)
        self.assertTrue(
            inspector.has_table("performance_ingestion_history")
        )
        self.assertTrue(inspector.has_table("performance_event_registry"))

    def test_upgrades_revision_0004_without_losing_data(self):
        with self.engine.connect() as connection:
            config = _build_alembic_config(connection)
            command.upgrade(config, "0004_performance_attribution")
            connection.commit()

        with self.engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO performance_ingestion_history "
                    "(ingestion_id, event_key, payload_hash, status, "
                    "sync_status, retry_count, received_at) VALUES "
                    "('keep-ing-004', 'keep-event-004', 'keep-hash-004', "
                    "'ACCEPTED', 'SYNCED', 0, CURRENT_TIMESTAMP)"
                )
            )

        result = run_database_migrations(self.engine)
        inspector = inspect(self.engine)
        with self.engine.connect() as connection:
            ingestion_count = connection.execute(
                text(
                    "SELECT COUNT(*) FROM performance_ingestion_history "
                    "WHERE ingestion_id = 'keep-ing-004'"
                )
            ).scalar_one()

        self.assertEqual(result["revision"], HEAD_REVISION)
        self.assertEqual(ingestion_count, 1)
        self.assertTrue(
            inspector.has_table("marketplace_connector_accounts")
        )
        self.assertTrue(inspector.has_table("marketplace_sync_cursors"))
        self.assertTrue(inspector.has_table("marketplace_sync_runs"))
        self.assertTrue(
            inspector.has_table("marketplace_sync_dead_letters")
        )


    def test_upgrades_revision_0005_without_losing_data(self):
        with self.engine.connect() as connection:
            config = _build_alembic_config(connection)
            command.upgrade(config, "0005_marketplace_connectors")
            connection.commit()

        with self.engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO marketplace_connector_accounts "
                    "(account_id, marketplace, display_name, connector_type, "
                    "settings_json, status, sync_enabled, "
                    "sync_interval_minutes, rate_limit_requests, "
                    "rate_limit_window_seconds, consecutive_failures, "
                    "created_at, updated_at) VALUES "
                    "('keep-account-005', 'mercado_livre', 'Keep account', "
                    "'mock', '{}', 'ACTIVE', 1, 60, 60, 60, 0, "
                    "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )
            )

        result = run_database_migrations(self.engine)
        inspector = inspect(self.engine)
        with self.engine.connect() as connection:
            account_count = connection.execute(
                text(
                    "SELECT COUNT(*) FROM marketplace_connector_accounts "
                    "WHERE account_id = 'keep-account-005'"
                )
            ).scalar_one()

        self.assertEqual(result["revision"], HEAD_REVISION)
        self.assertEqual(account_count, 1)
        self.assertTrue(inspector.has_table("runtime_secret_records"))
        self.assertTrue(inspector.has_table("marketplace_oauth_sessions"))
        self.assertTrue(inspector.has_table("marketplace_listing_mappings"))

    def test_second_run_is_idempotent(self):
        first_result = run_database_migrations(self.engine)
        second_result = run_database_migrations(self.engine)

        self.assertEqual(first_result["revision"], HEAD_REVISION)
        self.assertEqual(second_result["revision"], HEAD_REVISION)
        self.assertEqual(
            second_result["action"],
            "upgraded_versioned_database",
        )

    def test_refuses_partial_unversioned_schema(self):
        metadata = MetaData()
        Table(
            "publication_queue",
            metadata,
            Column("id", Integer, primary_key=True),
            Column("sku", String, nullable=False),
            Column("title", String, nullable=False),
        )
        metadata.create_all(self.engine)

        with self.assertRaises(DatabaseMigrationSafetyError):
            run_database_migrations(self.engine)

        self.assertFalse(inspect(self.engine).has_table("products"))


if __name__ == "__main__":
    unittest.main()
