"""End-to-end tests. They need a migrated PostgreSQL database (see DATABASE_URL).

Use a throwaway database: the tests create accounts and data in it.
Run: pytest backend/tests/test_app.py
"""
import uuid
from decimal import Decimal

from fastapi.testclient import TestClient

from backend.app.core.database import SessionLocal
from backend.app.main import app
from backend.app.models.external_product_mapping import ExternalProductMapping
from backend.app.models.woocommerce_connection import WooCommerceConnection
from backend.app.tasks.webhook_tasks import apply_order

client = TestClient(app)


def account():
    response = client.post("/api/v1/auth/register", json={
        "email": f"{uuid.uuid4().hex}@example.com", "password": "password123",
        "full_name": "Test", "organization_name": "Test shop"})
    assert response.status_code == 201, response.text
    body = response.json()
    return ({"Authorization": f"Bearer {body['token']}"},
            uuid.UUID(body["organizations"][0]["id"]))


def setup_stock():
    headers, org = account()
    base = f"/api/v1/organizations/{org}"
    warehouse = client.post(f"{base}/warehouses/", headers=headers,
                            json={"name": "Main", "code": "MAIN", "address": "x"}).json()
    product = client.post(f"{base}/products/", headers=headers, json={
        "sku": "A1", "title": "Mug", "purchase_price": 1, "selling_price": 2}).json()
    client.post(f"{base}/inventory/warehouses/{warehouse['id']}/receive", headers=headers,
                json={"product_id": product["id"], "quantity": 10})
    return headers, org, base, warehouse, product


def quantity(base, headers) -> Decimal:
    return Decimal(client.get(f"{base}/inventory/", headers=headers).json()[0]["quantity"])


def test_other_accounts_cannot_see_data():
    _, org, base, *_ = setup_stock()
    assert client.get(f"{base}/products/").status_code == 401
    stranger, _ = account()
    assert client.get(f"{base}/products/", headers=stranger).status_code == 404


def test_stock_rules_and_duplicates():
    headers, _, base, warehouse, product = setup_stock()
    url = f"{base}/inventory/warehouses/{warehouse['id']}/issue"
    body = {"product_id": product["id"], "quantity": 99}
    assert client.post(url, headers=headers, json=body).status_code == 409
    assert client.post(f"{base}/products/", headers=headers, json={
        "sku": "A1", "title": "Again", "purchase_price": 1,
        "selling_price": 2}).status_code == 409
    rows = client.get(f"{base}/inventory/", headers=headers).json()
    assert client.get(f"{base}/inventory/{rows[0]['id']}/movements",
                      headers=headers).status_code == 200


def test_order_is_deducted_once_and_restored_on_cancel():
    headers, org, base, warehouse, product = setup_stock()
    with SessionLocal() as db:
        store = WooCommerceConnection(
            organization_id=org, store_url="https://shop.example",
            default_warehouse_id=uuid.UUID(warehouse["id"]), webhook_secret="s")
        db.add(store)
        db.flush()
        db.add(ExternalProductMapping(
            organization_id=org, connection_id=store.id,
            product_id=uuid.UUID(product["id"]), external_product_id="7"))
        db.commit()
        store_id = store.id

    def send(status):
        with SessionLocal() as db, db.begin():
            return apply_order(db, org, store_id, "order.updated", {
                "id": 1, "status": status,
                "line_items": [{"product_id": 7, "variation_id": 0, "quantity": 3}]})

    send("pending")
    assert quantity(base, headers) == 10
    send("processing")
    send("completed")
    assert quantity(base, headers) == 7
    send("cancelled")
    send("cancelled")
    assert quantity(base, headers) == 10


def test_assistant_answers_without_a_model():
    headers, _, base, *_ = setup_stock()
    response = client.post(f"{base}/assistant/chat", headers=headers, json={"question": "low?"})
    assert response.status_code == 200
    assert response.json()["source"] in ("rules", "model")
