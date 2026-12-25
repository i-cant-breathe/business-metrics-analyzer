"""Бизнес-правила BR-05 … BR-08 (реализация Валерии, независимая от пакета Маши)."""
from dataclasses import asdict, dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.valeria.exceptions import (
    InvalidPlanError, InvalidSaleError, MissingPlanError, UnknownCurrencyError,
)

BASE = "RUB"
EXCLUDED_STATUSES = {"cancelled", "refunded"}
_CENT = Decimal("0.01")


@dataclass(frozen=True)
class SaleRecord:
    id: int
    manager: str
    amount: Decimal
    currency: str = BASE
    status: str = "completed"


@dataclass(frozen=True)
class ManagerKpi:
    manager: str
    revenue: Decimal
    plan: Decimal
    achievement_pct: Decimal
    bonus_rate: Decimal
    bonus: Decimal
    sales_counted: int
    sales_excluded: int


def _round(value: Decimal) -> Decimal:
    return value.quantize(_CENT, rounding=ROUND_HALF_UP)


def convert_to_base(amount: Decimal, currency: str, rates: dict[str, Decimal]) -> Decimal:
    """BR-05: перевод в RUB по курсу, округление до копеек."""
    if currency == BASE:
        return _round(amount)
    if currency not in rates:
        raise UnknownCurrencyError(f"Нет курса для валюты {currency}")
    return _round(amount * rates[currency])


def achievement(revenue: Decimal, plan: Decimal) -> Decimal:
    """BR-06: % выполнения плана."""
    if plan <= 0:
        raise InvalidPlanError("План должен быть больше нуля")
    return _round(revenue * 100 / plan)


def bonus_rate(pct: Decimal) -> Decimal:
    """BR-07: <80% → 0; [80;100) → 3%; [100;120) → 5%; ≥120% → 8%."""
    if pct >= 120:
        return Decimal("0.08")
    if pct >= 100:
        return Decimal("0.05")
    if pct >= 80:
        return Decimal("0.03")
    return Decimal("0")


def is_counted(sale: SaleRecord) -> bool:
    """BR-08: cancelled и refunded не учитываются."""
    return sale.status not in EXCLUDED_STATUSES


def foreign_currencies(sales: list[SaleRecord]) -> set[str]:
    return {s.currency for s in sales if is_counted(s) and s.currency != BASE}


def build_report(
    sales: list[SaleRecord], plans: dict[str, Decimal], rates: dict[str, Decimal]
) -> list[ManagerKpi]:
    totals = {m: Decimal("0") for m in plans}
    counted = {m: 0 for m in plans}
    excluded = {m: 0 for m in plans}

    for sale in sales:
        if sale.manager not in plans:
            raise MissingPlanError(f"Для менеджера {sale.manager} не задан план")
        if not is_counted(sale):
            excluded[sale.manager] += 1
            continue
        if sale.amount <= 0:
            raise InvalidSaleError(f"Продажа {sale.id}: сумма должна быть больше нуля")
        totals[sale.manager] += convert_to_base(sale.amount, sale.currency, rates)
        counted[sale.manager] += 1

    result = []
    for manager in sorted(plans):
        revenue = _round(totals[manager])
        pct = achievement(revenue, plans[manager])
        rate = bonus_rate(pct)
        result.append(ManagerKpi(
            manager, revenue, plans[manager], pct, rate, _round(revenue * rate),
            counted[manager], excluded[manager],
        ))
    return result


def report_to_dict(report: list[ManagerKpi]) -> list[dict]:
    return [
        {k: str(v) if isinstance(v, Decimal) else v for k, v in asdict(r).items()}
        for r in report
    ]
