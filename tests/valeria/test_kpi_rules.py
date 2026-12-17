from decimal import Decimal as D

import pytest

from app.valeria.exceptions import (
    InvalidPlanError, InvalidSaleError, MissingPlanError, UnknownCurrencyError,
)
from app.valeria.kpi import (
    SaleRecord, achievement, bonus_rate, build_report, convert_to_base, foreign_currencies,
    is_counted, report_to_dict,
)

RATES = {"USD": D("80"), "EUR": D("100.555")}


def test_br05_conversion():
    assert convert_to_base(D("5"), "RUB", RATES) == D("5.00")
    assert convert_to_base(D("10"), "USD", RATES) == D("800.00")
    assert convert_to_base(D("1"), "EUR", RATES) == D("100.56")
    with pytest.raises(UnknownCurrencyError):
        convert_to_base(D("1"), "GBP", RATES)


@pytest.mark.parametrize("rev,plan,exp", [
    ("0", "10", "0.00"), ("5", "10", "50.00"), ("10", "10", "100.00"),
    ("1", "3", "33.33"), ("2", "3", "66.67"), ("30", "10", "300.00"),
])
def test_br06(rev, plan, exp):
    assert achievement(D(rev), D(plan)) == D(exp)


@pytest.mark.parametrize("plan", ["0", "-1"])
def test_br06_bad_plan(plan):
    with pytest.raises(InvalidPlanError):
        achievement(D("1"), D(plan))


@pytest.mark.parametrize("pct,rate", [
    ("0", "0"), ("79.99", "0"), ("80", "0.03"), ("99.99", "0.03"),
    ("100", "0.05"), ("119.99", "0.05"), ("120", "0.08"), ("1000", "0.08"),
])
def test_br07_boundaries(pct, rate):
    assert bonus_rate(D(pct)) == D(rate)


@pytest.mark.parametrize("status,ok", [("new", True), ("completed", True),
                                       ("cancelled", False), ("refunded", False)])
def test_br08_statuses(status, ok):
    assert is_counted(SaleRecord(1, "A", D("1"), "RUB", status)) is ok


def test_br08_non_positive_amount():
    with pytest.raises(InvalidSaleError):
        build_report([SaleRecord(1, "A", D("-1"))], {"A": D("10")}, {})


def test_foreign_currencies_ignores_excluded():
    sales = [SaleRecord(1, "A", D("1"), "USD"), SaleRecord(2, "A", D("1"), "EUR", "refunded"),
             SaleRecord(3, "A", D("1"))]
    assert foreign_currencies(sales) == {"USD"}


def test_full_report():
    sales = [
        SaleRecord(1, "Иванов", D("50000")),
        SaleRecord(2, "Иванов", D("1000"), "USD"),
        SaleRecord(3, "Иванов", D("77777"), "RUB", "refunded"),
        SaleRecord(4, "Петров", D("30000")),
    ]
    plans = {"Иванов": D("100000"), "Петров": D("50000"), "Сидоров": D("1")}
    rep = {r.manager: r for r in build_report(sales, plans, RATES)}
    assert rep["Иванов"].revenue == D("130000.00")
    assert rep["Иванов"].bonus == D("10400.00")
    assert (rep["Иванов"].sales_counted, rep["Иванов"].sales_excluded) == (2, 1)
    assert rep["Петров"].bonus_rate == D("0")
    assert rep["Сидоров"].revenue == D("0.00")


def test_missing_plan():
    with pytest.raises(MissingPlanError):
        build_report([SaleRecord(1, "X", D("1"))], {}, {})


def test_dict_export():
    d = report_to_dict(build_report([SaleRecord(1, "A", D("100"))], {"A": D("100")}, {}))
    assert d[0]["bonus"] == "5.00" and d[0]["sales_counted"] == 1
