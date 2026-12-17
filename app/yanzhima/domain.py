"""Второй уровень валидации — доменные (бизнес) правила."""
from datetime import date

from app.yanzhima.exceptions import BusinessRuleError, ValidationError
from app.yanzhima.models import SALE_STATUSES

# Допустимые переходы статуса продажи
ALLOWED_TRANSITIONS = {
    "new": {"completed", "cancelled"},
    "completed": {"refunded"},
    "cancelled": set(),
    "refunded": set(),
}


def check_sale(sold_at: date, status: str, today: date | None = None) -> None:
    today = today or date.today()
    if status not in SALE_STATUSES:
        raise ValidationError(f"Неизвестный статус продажи: {status}")
    if sold_at > today:
        raise BusinessRuleError("Дата продажи не может быть в будущем")


def check_status_transition(old: str, new: str) -> None:
    if old == new:
        return
    if new not in ALLOWED_TRANSITIONS.get(old, set()):
        raise BusinessRuleError(f"Переход статуса {old} -> {new} запрещён")


def check_kpi_period(period: str, today: date | None = None) -> None:
    today = today or date.today()
    year, month = (int(p) for p in period.split("-"))
    if (year, month) > (today.year, today.month):
        raise BusinessRuleError("Нельзя вводить KPI за будущий период")


def check_product_deactivation(open_sales: int) -> None:
    """Товар с незавершёнными (new) продажами деактивировать нельзя."""
    if open_sales > 0:
        raise BusinessRuleError(
            f"Нельзя деактивировать товар: незавершённых продаж — {open_sales}"
        )
