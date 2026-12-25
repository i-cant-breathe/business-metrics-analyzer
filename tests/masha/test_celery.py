from datetime import date

import pytest

from app.masha import tasks
from app.masha.celery_app import celery_app
from app.masha.database import create_session_factory, init_db
from app.masha.services import BusinessService, SaleInput
from app.masha.exceptions import ValidationError


@pytest.fixture
def eager_service(monkeypatch):
    factory = create_session_factory("sqlite:///:memory:")
    init_db(factory)

    service = BusinessService(factory)

    monkeypatch.setattr(
        tasks, "BusinessService", lambda: service
    )

    monkeypatch.setattr(
        celery_app.conf, "task_always_eager", True
    )

    monkeypatch.setattr(
        celery_app.conf, "task_store_eager_result", False
    )

    monkeypatch.setattr(
        celery_app.conf, "task_eager_propagates", False
    )

    yield service
    factory.kw["bind"].dispose()


def test_recalculate_kpi_success(eager_service):
    manager_id = eager_service.create_manager("Manager")

    sale = SaleInput(
        source_id="SALE-001",
        sale_date=date(2026, 12, 1),
        revenue=10000,
        cost=6000,
        orders_count=20,
        manager_id=manager_id,
    )

    eager_service.import_sales("2026-12", [sale])

    task = tasks.recalculate_kpi.delay("2026-12")

    assert task.successful()
    assert task.get()["profitability"] == "40.00"
    assert task.get()["avg_check"] == "500.00"


def test_recalculate_invalid_month(eager_service):
    task = tasks.recalculate_kpi.delay("2026-13")

    assert task.failed()

    with pytest.raises(ValidationError):
        task.get()