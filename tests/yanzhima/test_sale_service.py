from datetime import date
from decimal import Decimal

import pytest

from app.yanzhima.exceptions import (
    AppError, BusinessRuleError, ConflictError, NotFoundError, ValidationError,
)
from app.yanzhima.schemas import SaleCreate, SaleUpdate
from app.yanzhima.services import SaleService
from tests.yanzhima.fakes import integrity_error, make_uow_factory

TODAY = date(2026, 6, 15)


@pytest.fixture
def factory():
    return make_uow_factory()


@pytest.fixture
def svc(factory):
    return SaleService(factory, today=lambda: TODAY)


def sale_data(**kw):
    base = dict(product_name="Ноутбук", manager_name="Иванов", amount=Decimal("1000.50"),
                sold_at=date(2026, 6, 1))
    base.update(kw)
    return SaleCreate(**base)


def test_create_assigns_id_and_commits(svc, factory):
    sale = svc.create(sale_data())
    assert sale.id == 1 and sale.status == "new"
    assert factory.uows[-1].committed == 1


def test_create_rejects_future_date(svc):
    with pytest.raises(BusinessRuleError):
        svc.create(sale_data(sold_at=date(2026, 7, 1)))


def test_create_rejects_unknown_status(svc):
    with pytest.raises(ValidationError):
        svc.create(sale_data(status="weird"))


def test_db_constraint_violation_becomes_conflict(svc, factory):
    factory.sales.fail_with = integrity_error()
    with pytest.raises(ConflictError):
        svc.create(sale_data())


def test_get_missing_raises_not_found(svc):
    with pytest.raises(NotFoundError):
        svc.get(42)


def test_list_returns_all(svc):
    svc.create(sale_data())
    svc.create(sale_data(product_name="Мышь"))
    assert [s.product_name for s in svc.list()] == ["Ноутбук", "Мышь"]


def test_update_valid_transition(svc):
    sale = svc.create(sale_data())
    updated = svc.update(sale.id, SaleUpdate(status="completed"))
    assert updated.status == "completed"


def test_update_invalid_transition(svc):
    sale = svc.create(sale_data())
    svc.update(sale.id, SaleUpdate(status="cancelled"))
    with pytest.raises(BusinessRuleError):
        svc.update(sale.id, SaleUpdate(status="completed"))


def test_partial_update_keeps_other_fields(svc):
    sale = svc.create(sale_data())
    svc.update(sale.id, SaleUpdate(quantity=5))
    got = svc.get(sale.id)
    assert got.quantity == 5 and got.product_name == "Ноутбук"


def test_update_missing(svc):
    with pytest.raises(NotFoundError):
        svc.update(7, SaleUpdate(quantity=2))


def test_delete(svc):
    sale = svc.create(sale_data())
    svc.delete(sale.id)
    with pytest.raises(NotFoundError):
        svc.get(sale.id)


def test_delete_missing(svc):
    with pytest.raises(NotFoundError):
        svc.delete(1)


@pytest.mark.parametrize("exc", [BusinessRuleError, ValidationError, NotFoundError, ConflictError])
def test_all_errors_inherit_app_error(exc):
    assert issubclass(exc, AppError)


@pytest.mark.parametrize("exc,code", [
    (ValidationError, 422), (BusinessRuleError, 422), (NotFoundError, 404),
    (ConflictError, 409), (AppError, 500),
])
def test_http_status_mapping(exc, code):
    assert exc.http_status == code
