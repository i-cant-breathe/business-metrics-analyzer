"""Уровень 2 валидации — доменные правила (чистые функции)."""
from datetime import date
from decimal import Decimal

from app.lera.exceptions import BusinessRuleError, ValidationError
from app.lera.models import SALE_STATUSES

MAX_PRICE_CHANGE_RATIO = Decimal("0.5")  # цена не меняется более чем на 50% за раз

_TRANSITIONS = {
    "new": {"completed", "cancelled"},
    "completed": {"refunded"},
    "cancelled": set(),
    "refunded": set(),
}


def check_price_change(old: Decimal, new: Decimal) -> None:
    if abs(new - old) / old > MAX_PRICE_CHANGE_RATIO:
        raise BusinessRuleError("Цена не может меняться более чем на 50% за одну операцию")


def check_sale_fields(sold_at: date, status: str, today: date) -> None:
    if status not in SALE_STATUSES:
        raise ValidationError(f"Неизвестный статус продажи: {status}")
    if sold_at > today:
        raise BusinessRuleError("Дата продажи не может быть в будущем")


def check_sale_product(product_exists: bool, product_active: bool, sku: str) -> None:
    if not product_exists:
        raise BusinessRuleError(f"Товар с SKU {sku} не найден")
    if not product_active:
        raise BusinessRuleError(f"Товар {sku} деактивирован, продажа невозможна")


def check_transition(old: str, new: str) -> None:
    if old != new and new not in _TRANSITIONS.get(old, set()):
        raise BusinessRuleError(f"Переход статуса {old} -> {new} запрещён")


def check_kpi_period(period: str, today: date) -> None:
    year, month = map(int, period.split("-"))
    if (year, month) > (today.year, today.month):
        raise BusinessRuleError("Нельзя вносить KPI за будущий период")
