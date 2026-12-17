"""Сквозные тесты HTTP -> сервис -> SQLite и работа middleware-обёртки (D2b)."""
from decimal import Decimal

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.lera.exceptions import ConflictError
from app.lera.middleware import ErrorMappingMiddleware

PRODUCT = {"sku": "kb-100", "name": "Клавиатура", "price": "2500.00"}
SALE = {"product_sku": "kb-100", "manager_name": "Иванов", "amount": "2500.00", "sold_at": "2026-01-10"}
KPI = {"manager_name": "Иванов", "period": "2026-01", "plan": "100000"}


def test_product_crud_flow(client):
    r = client.post("/products", json=PRODUCT)
    assert r.status_code == 201 and r.json()["sku"] == "KB-100"
    pid = r.json()["id"]
    assert client.get(f"/products/{pid}").json()["name"] == "Клавиатура"
    r = client.patch(f"/products/{pid}", json={"price": "3000"})
    assert Decimal(r.json()["price"]) == Decimal("3000")
    assert len(client.get("/products").json()) == 1
    assert client.delete(f"/products/{pid}").status_code == 204
    assert client.get(f"/products/{pid}").status_code == 404


def test_sale_flow_requires_existing_product(client):
    r = client.post("/sales", json=SALE)
    assert r.status_code == 422 and r.json()["error"] == "business_rule_violation"
    client.post("/products", json=PRODUCT)
    r = client.post("/sales", json=SALE)
    assert r.status_code == 201 and r.json()["product_sku"] == "KB-100"
    sid = r.json()["id"]
    assert client.patch(f"/sales/{sid}", json={"status": "completed"}).json()["status"] == "completed"
    assert client.patch(f"/sales/{sid}", json={"status": "new"}).status_code == 422
    assert client.delete(f"/sales/{sid}").status_code == 204


def test_kpi_flow(client):
    r = client.post("/kpi", json=KPI)
    assert r.status_code == 201
    kid = r.json()["id"]
    assert client.post("/kpi", json=KPI).status_code == 409
    assert Decimal(client.patch(f"/kpi/{kid}", json={"fact": "500"}).json()["fact"]) == Decimal("500")
    assert client.delete(f"/kpi/{kid}").status_code == 204


def test_middleware_maps_conflict_409(client):
    client.post("/products", json=PRODUCT)
    r = client.post("/products", json=PRODUCT)
    assert r.status_code == 409 and r.json()["error"] == "conflict"


def test_middleware_maps_business_rule_422(client):
    pid = client.post("/products", json=PRODUCT).json()["id"]
    r = client.patch(f"/products/{pid}", json={"price": "9999"})
    assert r.status_code == 422 and r.json()["error"] == "business_rule_violation"


def test_middleware_not_found_404(client):
    for path in ("/products/404", "/sales/404", "/kpi/404"):
        r = client.get(path)
        assert r.status_code == 404 and r.json()["error"] == "not_found"


def test_pydantic_validation_still_422(client):
    assert client.post("/products", json={**PRODUCT, "price": "-1"}).status_code == 422
    assert client.post("/kpi", json={**KPI, "period": "2026-13"}).status_code == 422


def test_unexpected_exception_hidden_as_500():
    app = FastAPI()
    app.add_middleware(ErrorMappingMiddleware)

    @app.get("/boom")
    def boom():
        raise RuntimeError("секрет")

    @app.get("/conflict")
    def conflict():
        raise ConflictError("дубль")

    c = TestClient(app)
    r = c.get("/boom")
    assert r.status_code == 500 and "секрет" not in r.text
    assert c.get("/conflict").status_code == 409
