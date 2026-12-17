from decimal import Decimal

import pytest

from app.lera.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.lera.schemas import ProductCreate, ProductUpdate
from app.lera.services import ProductService


@pytest.fixture
def svc(uow_factory):
    return ProductService(uow_factory)


def prod(**kw):
    base = dict(sku="abc-1", name="Ноутбук", price=Decimal("1000"))
    base.update(kw)
    return ProductCreate(**base)


def test_create_persists_and_normalizes_sku(svc, uow_factory):
    p = svc.create(prod())
    assert p.id == 1 and p.sku == "ABC-1"
    with uow_factory() as uow:
        assert uow.products.get_by_sku("ABC-1").name == "Ноутбук"


def test_duplicate_sku_conflict(svc):
    svc.create(prod())
    with pytest.raises(ConflictError):
        svc.create(prod(name="Другой"))


def test_get_list(svc):
    svc.create(prod())
    svc.create(prod(sku="xyz-2"))
    assert [p.sku for p in svc.list()] == ["ABC-1", "XYZ-2"]
    assert svc.get(2).sku == "XYZ-2"


def test_get_missing(svc):
    with pytest.raises(NotFoundError):
        svc.get(99)


def test_update_price_within_limit(svc):
    p = svc.create(prod())
    assert svc.update(p.id, ProductUpdate(price=Decimal("1400"))).price == Decimal("1400")


def test_update_price_over_limit_rejected_and_rolled_back(svc):
    p = svc.create(prod())
    with pytest.raises(BusinessRuleError):
        svc.update(p.id, ProductUpdate(price=Decimal("2000")))
    assert svc.get(p.id).price == Decimal("1000.00")


def test_deactivate_allowed(svc):
    p = svc.create(prod())
    assert svc.update(p.id, ProductUpdate(is_active=False)).is_active is False


def test_delete(svc):
    p = svc.create(prod())
    svc.delete(p.id)
    with pytest.raises(NotFoundError):
        svc.get(p.id)
    with pytest.raises(NotFoundError):
        svc.delete(p.id)
