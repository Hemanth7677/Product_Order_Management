"""Live lab verification. Run after both migration jobs and product API start."""
import json
from pathlib import Path
import subprocess
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ['docker', 'compose', '-f', 'compose.stage2.yaml']


def sql(service, user, db, query):
    return subprocess.check_output(COMPOSE + ['exec', '-T', service, 'psql', '-X', '-v', 'ON_ERROR_STOP=1', '-U', user, '-d', db, '-Atc', query], cwd=ROOT, text=True).strip()


def product_sql(query):
    return sql('product-db', 'products', 'products', query)


def order_sql(query):
    return sql('order-db', 'order_app', 'orderflow_orders', query)


def check(actual, expected):
    if actual != expected:
        raise AssertionError(f'Expected {expected!r}, got {actual!r}')


def main():
    tables = "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"
    check(product_sql(tables).splitlines(), ['alembic_version', 'products'])
    check(order_sql(tables).splitlines(), ['alembic_version', 'order_items', 'orders'])
    check(product_sql('SELECT version_num FROM alembic_version'), '0001_products')
    check(order_sql('SELECT version_num FROM alembic_version'), '0001_orders')
    check(order_sql("SELECT count(*) FROM pg_constraint WHERE contype='f' AND conrelid='order_items'::regclass"), '1')
    check(order_sql("SELECT confrelid::regclass::text FROM pg_constraint WHERE contype='f' AND conrelid='order_items'::regclass"), 'orders')
    sku = 'LAB-' + uuid.uuid4().hex[:12]
    req = urllib.request.Request('http://127.0.0.1:8003/api/v1/products', data=json.dumps({'sku':sku,'name':'Lab Mouse','price':'500.00','stock':10}).encode(), headers={'Content-Type':'application/json'}, method='POST')
    with urllib.request.urlopen(req, timeout=10) as resp:
        check(resp.status, 201)
        data = json.load(resp)
    check(product_sql(f"SELECT stock FROM products WHERE id={int(data['id'])}"), '10')
    print('PASS: both schemas, migration histories, local foreign key and isolated product write.')
    print('Demo product remains in the lab database; no Stage 1 data was changed.')

if __name__ == '__main__':
    main()
