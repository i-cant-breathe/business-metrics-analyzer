from datetime import date
from decimal import Decimal

import pytest

from app.yanzhima.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.yanzhima.schemas import ProductCreate, ProductUpdate, SaleCreate, SaleUpdate
from app.yanzhima.services import ProductService, SaleService
from tests.yanzhima.fakes import integrity_error, make_uow_factory

TODAY = date(2026, 6, 15)


@pytest.fixture
def factory():
    return make_uow_factory()


@pytest.fixture
def svc(factory):
    return ProductService(factory)


def prod(**kw):
    base = dict(sku="nb-100", name="Ноутбук", price=Decimal("1000"))
    base.update(kw)
    return ProductCreate(**base)


def test_create_normalizes_sku_and_commits(svc, factory):
    p = svc.create(prod())
    assert p.id == 1 and p.sku == "NB-100" and p.is_active
    assert factory.uows[-1].committed == 1


def test_duplicate_sku_conflict(svc):
    svc.create(prod())
    with pytest.raises(ConflictError):
        svc.create(prod(name="Другой"))


def test_db_error_becomes_conflict(svc, factory):
    factory.products.fail_with = integrity_error()
    with pytest.raises(ConflictError):
        svc.create(prod())


def test_get_list_update_delete(svc):
    p = svc.create(prod())
    svc.create(prod(sku="ms-200", name="Мышь"))
    assert [x.sku for x in svc.list()] == ["NB-100", "MS-200"]
    assert svc.update(p.id, ProductUpdate(price=Decimal("1200"))).price == Decimal("1200")
    svc.delete(p.id)
    with pytest.raises(NotFoundError):
        svc.get(p.id)


def test_missing_product(svc):
    with pytest.raises(NotFoundError):
        svc.get(9)
    with pytest.raises(NotFoundError):
        svc.update(9, ProductUpdate(name="x"))
    with pytest.raises(NotFoundError):
        svc.delete(9)


def test_cannot_deactivate_with_open_sales(factory, svc):
    p = svc.create(prod())
    sales = SaleService(factory, today=lambda: TODAY)
    sales.create(SaleCreate(product_name="Ноутбук", manager_name="М", amount=Decimal("5"),
                            sold_at=date(2026, 6, 1)))
    with pytest.raises(BusinessRuleError, match="незавершённых"):
        svc.update(p.id, ProductUpdate(is_active=False))
    assert svc.get(p.id).is_active is True


def test_can_deactivate_after_sale_completed(factory, svc):
    p = svc.create(prod())
    sales = SaleService(factory, today=lambda: TODAY)
    s = sales.create(SaleCreate(product_name="Ноутбук", manager_name="М", amount=Decimal("5"),
                                sold_at=date(2026, 6, 1)))
    sales.update(s.id, SaleUpdate(status="completed"))
    assert svc.update(p.id, ProductUpdate(is_active=False)).is_active is False


def test_deactivation_without_sales_ok(svc):
    p = svc.create(prod())
    assert svc.update(p.id, ProductUpdate(is_active=False)).is_active is False
