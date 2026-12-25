from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select, func

from app.masha.database import create_session_factory, init_db
from app.masha.services import BusinessService, SaleInput
from app.masha.models import Sale, Manager, KpiMetric
from app.masha.exceptions import (
    ConflictError,
    ValidationError,
    NotFoundError,
)


@pytest.fixture
def factory():
    factory = create_session_factory("sqlite:///:memory:")
    init_db(factory)
    yield factory
    factory.kw["bind"].dispose()


@pytest.fixture
def service(factory):
    return BusinessService(factory)


@pytest.fixture
def sale(service):
    manager_id = service.create_manager("Manager")

    return SaleInput(
        source_id="SALE-001",
        sale_date=date(2026, 12, 1),
        revenue=10000,
        cost=6000,
        orders_count=20,
        manager_id=manager_id,
    )


# BR-05 и BR-06
def test_kpi_calculation(service, sale):
    service.import_sales("2026-12", [sale])
    result = service.calculate_for_month("2026-12")

    assert result["revenue"] == Decimal("10000")
    assert result["cost"] == Decimal("6000")
    assert result["profitability"] == Decimal("40.00")
    assert result["avg_check"] == Decimal("500.00")


def test_zero_revenue(service):
    result = service.calculate_for_month("2026-12")

    assert result["profitability"] == Decimal("0")
    assert result["avg_check"] == Decimal("0")


# BR-07
def test_delete_manager_with_sales(service, sale):
    service.import_sales("2026-12", [sale])

    with pytest.raises(ConflictError):
        service.delete_manager(sale.manager_id)


def test_delete_manager_without_sales(service, factory):
    manager_id = service.create_manager("Manager")
    service.delete_manager(manager_id)

    with factory() as session:
        assert session.get(Manager, manager_id) is None


def test_manager_not_found(service):
    with pytest.raises(NotFoundError):
        service.delete_manager(999)


# BR-08
def test_idempotent_import(service, factory, sale):
    service.import_sales("2026-12", [sale])
    service.import_sales("2026-12", [sale])

    with factory() as session:
        count = session.scalar(select(func.count(Sale.id)))
        assert count == 1


def test_idempotent_kpi(service, factory, sale):
    service.import_sales("2026-12", [sale])

    first = service.calculate_for_month("2026-12")
    second = service.calculate_for_month("2026-12")

    assert first == second

    with factory() as session:
        count = session.scalar(select(func.count(KpiMetric.id)))
        assert count == 4


def test_invalid_month(service):
    with pytest.raises(ValidationError):
        service.calculate_for_month("2026-13")


def test_sale_outside_period(service, sale):
    with pytest.raises(ValidationError):
        service.import_sales("2026-11", [sale])