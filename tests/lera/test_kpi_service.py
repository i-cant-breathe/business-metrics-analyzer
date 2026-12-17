from datetime import date
from decimal import Decimal

import pytest

from app.lera.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.lera.schemas import KpiCreate, KpiUpdate
from app.lera.services import KpiService

TODAY = date(2026, 6, 15)


@pytest.fixture
def svc(uow_factory):
    return KpiService(uow_factory, today=lambda: TODAY)


def kpi(**kw):
    base = dict(manager_name="Иванов", period="2026-05", plan=Decimal("100000"))
    base.update(kw)
    return KpiCreate(**base)


def test_create_defaults_fact_zero(svc):
    k = svc.create(kpi())
    assert k.id == 1 and k.fact == Decimal("0")


def test_future_period_rejected(svc):
    with pytest.raises(BusinessRuleError):
        svc.create(kpi(period="2026-12"))


def test_current_month_allowed(svc):
    assert svc.create(kpi(period="2026-06")).period == "2026-06"


def test_duplicate_manager_period_conflict(svc):
    svc.create(kpi())
    with pytest.raises(ConflictError):
        svc.create(kpi())


def test_other_period_ok(svc):
    svc.create(kpi())
    assert svc.create(kpi(period="2026-04")).id == 2


def test_update_get_list_delete(svc):
    k = svc.create(kpi())
    assert svc.update(k.id, KpiUpdate(fact=Decimal("50000"))).fact == Decimal("50000")
    assert len(svc.list()) == 1 and svc.get(k.id).plan == Decimal("100000.00")
    svc.delete(k.id)
    with pytest.raises(NotFoundError):
        svc.get(k.id)


def test_missing_kpi(svc):
    with pytest.raises(NotFoundError):
        svc.update(5, KpiUpdate(plan=Decimal("1")))
    with pytest.raises(NotFoundError):
        svc.delete(5)
