"""Offline checks: no database driver or running PostgreSQL required."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'backend'), str(ROOT / 'product-service')]
from app.split_models import Base as OrderBase
from product_app.db.base import Base as ProductBase
from product_app import models, reservation_models  # register product-owned tables


def migration_sql(service, config, variable, database):
    env = dict(os.environ, **{variable: f'postgresql+asyncpg://demo:demo@localhost/{database}'})
    return subprocess.run(
        [sys.executable, '-m', 'alembic', '-c', config, 'upgrade', 'head', '--sql'],
        cwd=ROOT / service, env=env, check=True, capture_output=True, text=True,
    ).stdout


class DatabaseBoundaries(unittest.TestCase):
    def test_product_metadata(self):
        self.assertEqual(set(ProductBase.metadata.tables), {'products', 'reservations', 'reservation_items'})

    def test_order_metadata(self):
        self.assertEqual(set(OrderBase.metadata.tables), {'orders', 'order_items'})

    def test_external_product_reference(self):
        table = OrderBase.metadata.tables['order_items']
        self.assertFalse(table.c.product_id.foreign_keys)
        self.assertFalse(table.c.product_id.nullable)
        self.assertEqual({fk.target_fullname for fk in table.c.order_id.foreign_keys}, {'orders.id'})

    def test_product_migration(self):
        sql = migration_sql('product-service', 'alembic.ini', 'PRODUCT_DATABASE_URL', 'products')
        self.assertIn('CREATE TABLE products', sql)
        self.assertNotIn('CREATE TABLE orders', sql)
        self.assertNotIn('CREATE TABLE order_items', sql)

    def test_order_migration(self):
        sql = migration_sql('backend', 'alembic.split.ini', 'ORDER_DATABASE_URL', 'orderflow_orders')
        self.assertIn('CREATE TABLE orders', sql)
        self.assertIn('CREATE TABLE order_items', sql)
        self.assertNotIn('CREATE TABLE products', sql)
        self.assertNotIn('REFERENCES products', sql)
        self.assertIn('REFERENCES orders', sql)

    def test_guard_rejects_legacy_database(self):
        for service, config, variable in [('backend', 'alembic.split.ini', 'ORDER_DATABASE_URL'), ('product-service', 'alembic.ini', 'PRODUCT_DATABASE_URL')]:
            with self.subTest(service=service):
                with self.assertRaises(subprocess.CalledProcessError):
                    migration_sql(service, config, variable, 'orders')

if __name__ == '__main__':
    unittest.main()
