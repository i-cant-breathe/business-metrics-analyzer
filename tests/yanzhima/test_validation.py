"""Уровень 1 (Pydantic) и уровень 2 (домен) — без сервисов."""
from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError as PydanticError

from app.yanzhima import domain
from app.yanzhima.exceptions import BusinessRuleError
from app.yanzhima.models import KpiMetric, Product, Sale
from app.yanzhima.schemas import KpiCreate, ProductCreate, SaleCreate


def base(**kw):
    d = dict(product_name="X", manager_name="M", amount=Decimal("1"), sold_at=date(2026, 1, 1))
    d.update(kw)
    return d


@pytest.mark.parametrize("bad", [
    dict(amount=Decimal("0")), dict(amount=Decimal("-5")), dict(quantity=0),
    dict(currency="RU"), dict(currency="R1B"), dict(product_name=""),
    dict(amount=Decimal("1.234")),
])
def test_sale_schema_rejects(bad):
    with pytest.raises(PydanticError):
        SaleCreate(**base(**bad))


def test_currency_normalized():
    assert SaleCreate(**base(currency="usd")).currency == "USD"


@pytest.mark.parametrize("period", ["2026-13", "26-01", "2026-1", "abc"])
def test_kpi_period_format(period):
    with pytest.raises(PydanticError):
        KpiCreate(manager_name="M", period=period, plan=Decimal("1"))


def test_kpi_plan_must_be_positive():
    with pytest.raises(PydanticError):
        KpiCreate(manager_name="M", period="2026-01", plan=Decimal("0"))


def test_domain_transitions():
    domain.check_status_transition("new", "completed")
    domain.check_status_transition("completed", "refunded")
    with pytest.raises(BusinessRuleError):
        domain.check_status_transition("refunded", "new")


def test_check_constraints_declared_in_models():
    names = {c.name for m in (Sale, KpiMetric, Product) for c in m.__table__.constraints}
    assert {"ck_sales_amount_positive", "ck_sales_quantity_positive", "ck_sales_status",
            "ck_kpi_plan_positive", "ck_kpi_fact_non_negative", "uq_kpi_manager_period",
            "ck_products_price_positive", "ck_products_sku_len"} <= names


@pytest.mark.parametrize("bad", [
    dict(sku="ab"), dict(sku="bad sku!"), dict(price=Decimal("0")), dict(name=""),
])
def test_product_schema_rejects(bad):
    data = dict(sku="abc-1", name="Ноутбук", price=Decimal("10"))
    data.update(bad)
    with pytest.raises(PydanticError):
        ProductCreate(**data)


def test_product_sku_normalized():
    assert ProductCreate(sku="abc-1", name="X", price=Decimal("1")).sku == "ABC-1"
