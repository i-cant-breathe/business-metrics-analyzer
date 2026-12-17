from datetime import date
from decimal import Decimal

import pytest

from app.lera.exceptions import BusinessRuleError, NotFoundError, ValidationError
from app.lera.schemas import ProductCreate, ProductUpdate, SaleCreate, SaleUpdate
from app.lera.services import ProductService, SaleService

TODAY = date(2026, 6, 15)


@pytest.fixture
def products(uow_factory):
    svc = ProductService(uow_factory)
    svc.create(ProductCreate(sku="nb-100", name="Ноутбук", price=Decimal("1000")))
    return svc


@pytest.fixture
def svc(uow_factory, products):
    return SaleService(uow_factory, today=lambda: TODAY)


def sale(**kw):
    base = dict(product_sku="nb-100", manager_name="Иванов", amount=Decimal("1000.50"),
                sold_at=date(2026, 6, 1))
    base.update(kw)
    return SaleCreate(**base)


def test_create_persisted(svc, uow_factory):
    s = svc.create(sale())
    assert s.id == 1 and s.status == "new" and s.product_sku == "NB-100"
    with uow_factory() as uow:
        assert uow.sales.get(1).amount == Decimal("1000.50")


def test_unknown_product_rejected(svc):
    with pytest.raises(BusinessRuleError, match="не найден"):
        svc.create(sale(product_sku="zzz-9"))
    assert svc.list() == []


def test_inactive_product_rejected(svc, products):
    products.update(1, ProductUpdate(is_active=False))
    with pytest.raises(BusinessRuleError, match="деактивирован"):
        svc.create(sale())


def test_future_date_rejected(svc):
    with pytest.raises(BusinessRuleError):
        svc.create(sale(sold_at=date(2026, 7, 1)))


def test_unknown_status_rejected(svc):
    with pytest.raises(ValidationError):
        svc.create(sale(status="weird"))


def test_status_flow(svc):
    s = svc.create(sale())
    assert svc.update(s.id, SaleUpdate(status="completed")).status == "completed"
    assert svc.update(s.id, SaleUpdate(status="refunded")).status == "refunded"
    with pytest.raises(BusinessRuleError):
        svc.update(s.id, SaleUpdate(status="new"))


def test_failed_update_does_not_persist(svc):
    s = svc.create(sale())
    svc.update(s.id, SaleUpdate(status="cancelled"))
    with pytest.raises(BusinessRuleError):
        svc.update(s.id, SaleUpdate(status="completed", quantity=99))
    got = svc.get(s.id)
    assert got.status == "cancelled" and got.quantity == 1


def test_partial_update(svc):
    s = svc.create(sale())
    svc.update(s.id, SaleUpdate(quantity=4))
    assert svc.get(s.id).quantity == 4 and svc.get(s.id).manager_name == "Иванов"


def test_list_get_delete(svc):
    a, b = svc.create(sale()), svc.create(sale(manager_name="Петров"))
    assert [x.id for x in svc.list()] == [a.id, b.id]
    svc.delete(a.id)
    with pytest.raises(NotFoundError):
        svc.get(a.id)
    with pytest.raises(NotFoundError):
        svc.update(a.id, SaleUpdate(quantity=2))
    with pytest.raises(NotFoundError):
        svc.delete(a.id)
