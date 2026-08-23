import os
import tempfile
from pathlib import Path
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.migration_runner import run_database_migrations
from app.products.product_engine import ProductEngine
from app.repositories.product_repository import ProductRepository


class ProductPersistenceTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_directory.name) / "products.db"
        self.engine = create_engine(f"sqlite:///{database_path}")
        run_database_migrations(self.engine)
        session_factory = sessionmaker(bind=self.engine)
        self.repository = ProductRepository(session_factory=session_factory)
        self.product_engine = ProductEngine(repository=self.repository)

    def tearDown(self):
        self.engine.dispose()
        self.temp_directory.cleanup()

    def test_same_sku_is_reused_and_updated_instead_of_rejected(self):
        created = self.product_engine.create_product(
            "SKU-001",
            "Camera",
            "Eletrônicos",
            "Generic",
            100,
            200,
            10,
        )
        unchanged = self.product_engine.create_product(
            "SKU-001",
            "Camera",
            "Eletrônicos",
            "Generic",
            100,
            200,
            10,
        )
        updated = self.product_engine.create_product(
            "SKU-001",
            "Camera Pro",
            "Eletrônicos",
            "Generic",
            110,
            250,
            12,
        )

        self.assertEqual(created["persistence_action"], "created")
        self.assertEqual(created["version"], 1)
        self.assertEqual(unchanged["persistence_action"], "unchanged")
        self.assertEqual(unchanged["version"], 1)
        self.assertEqual(updated["persistence_action"], "updated")
        self.assertEqual(updated["version"], 2)
        self.assertEqual(updated["name"], "Camera Pro")

    def test_products_remain_available_through_new_engine_instance(self):
        self.product_engine.create_product(
            "SKU-002",
            "Sensor",
            "Eletrônicos",
            "Generic",
            20,
            50,
            30,
        )
        new_engine = ProductEngine(repository=self.repository)
        product = new_engine.get_product("SKU-002")

        self.assertIsNotNone(product)
        self.assertEqual(product["sku"], "SKU-002")
        self.assertEqual(product["version"], 1)


if __name__ == "__main__":
    unittest.main()
