"""Проверка exception_handler: AppError -> JSON с правильным кодом."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.yanzhima.api import register_exception_handlers
from app.yanzhima.exceptions import BusinessRuleError, ConflictError, NotFoundError


def make_client():
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/nf")
    def nf(): raise NotFoundError("нет")

    @app.get("/conflict")
    def conflict(): raise ConflictError("дубль")

    @app.get("/rule")
    def rule(): raise BusinessRuleError("правило")

    return TestClient(app)


def test_handler_maps_status_and_body():
    c = make_client()
    r = c.get("/nf")
    assert r.status_code == 404 and r.json() == {"error": "not_found", "detail": "нет"}
    assert c.get("/conflict").status_code == 409
    assert c.get("/rule").status_code == 422
