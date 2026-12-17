"""Уровень 3 валидации: БД не пускает некорректные данные даже в обход приложения."""
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.lera.models import KpiMetric, Product, Sale


def flush_fails(uow_factory, entity):
    with uow_factory() as uow:
        uow.session.add(entity)
        with pytest.raises(IntegrityError):
            uow.session.flush()


def sale(**kw):
    base = dict(product_sku="ABC", manager_name="M", amount=Decimal("1"),
                currency="RUB", quantity=1, sold_at=date(2026, 1, 1), status="new")
    base.update(kw)
    return Sale(**base)


@pytest.mark.parametrize("kw", [
    dict(amount=Decimal("0")), dict(amount=Decimal("-1")), dict(quantity=0),
    dict(status="weird"), dict(currency="RU"),
])
def test_sale_constraints(uow_factory, kw):
    flush_fails(uow_factory, sale(**kw))


@pytest.mark.parametrize("kw", [dict(price=Decimal("0")), dict(sku="ab")])
def test_product_constraints(uow_factory, kw):
    base = dict(sku="ABC-1", name="x", price=Decimal("5"))
    base.update(kw)
    flush_fails(uow_factory, Product(**base))


def test_product_unique_sku(uow_factory):
    with uow_factory() as uow:
        uow.session.add(Product(sku="DUP-1", name="a", price=Decimal("1")))
        uow.session.flush()
        uow.session.add(Product(sku="DUP-1", name="b", price=Decimal("1")))
        with pytest.raises(IntegrityError):
            uow.session.flush()


@pytest.mark.parametrize("kw", [dict(plan=Decimal("0")), dict(fact=Decimal("-1"))])
def test_kpi_constraints(uow_factory, kw):
    base = dict(manager_name="M", period="2026-01", plan=Decimal("10"), fact=Decimal("0"))
    base.update(kw)
    flush_fails(uow_factory, KpiMetric(**base))


def test_kpi_unique_manager_period(uow_factory):
    with uow_factory() as uow:
        uow.session.add(KpiMetric(manager_name="M", period="2026-01", plan=Decimal("1")))
        uow.session.flush()
        uow.session.add(KpiMetric(manager_name="M", period="2026-01", plan=Decimal("2")))
        with pytest.raises(IntegrityError):
            uow.session.flush()
