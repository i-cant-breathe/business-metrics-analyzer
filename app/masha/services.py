import re
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.masha.database import SessionLocal
from app.masha.models import Manager
from app.masha.repository import Repository
from app.masha.exceptions import (
    ValidationError,
    NotFoundError,
    ConflictError,
)


class SaleInput(BaseModel):
    source_id: str = Field(min_length=1, max_length=80)
    sale_date: date
    revenue: Decimal = Field(
        gt=0, max_digits=12, decimal_places=2
    )
    cost: Decimal = Field(
        ge=0, max_digits=12, decimal_places=2
    )
    orders_count: int = Field(ge=1)
    manager_id: int = Field(gt=0)


def month_bounds(month):
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month):
        raise ValidationError("Формат периода: YYYY-MM")

    try:
        start = date.fromisoformat(f"{month}-01")

        if start.month == 12:
            end = date(start.year + 1, 1, 1)
        else:
            end = date(start.year, start.month + 1, 1)

        return start, end

    except ValueError as exc:
        raise ValidationError("Некорректный период") from exc


class BusinessService:
    def __init__(self, factory=SessionLocal):
        self.factory = factory

    def create_manager(self, name):
        with self.factory.begin() as session:
            manager = Manager(name=name)
            session.add(manager)
            session.flush()
            return manager.id

    # BR-07
    def delete_manager(self, manager_id):
        with self.factory.begin() as session:
            repo = Repository(session)
            manager = repo.get_manager(manager_id)

            if manager is None:
                raise NotFoundError("Менеджер не найден")

            if repo.manager_has_sales(manager_id):
                raise ConflictError(
                    "Нельзя удалить менеджера с заказами"
                )

            repo.delete_manager(manager)

    # BR-08
    def import_sales(self, month, sales):
        start, end = month_bounds(month)

        with self.factory.begin() as session:
            repo = Repository(session)

            for sale in sales:
                if not start <= sale.sale_date < end:
                    raise ValidationError(
                        "Дата продажи вне периода импорта"
                    )

                if repo.get_manager(sale.manager_id) is None:
                    raise NotFoundError("Менеджер не найден")

                repo.upsert_sale(sale.model_dump())

    def calculate_for_month(self, month):
        start, end = month_bounds(month)

        with self.factory.begin() as session:
            repo = Repository(session)
            revenue, cost, orders = repo.totals(start, end)

            # BR-05
            profitability = (
                (revenue - cost) / revenue * 100
                if revenue > 0 else Decimal("0")
            )

            # BR-06
            avg_check = (
                revenue / orders
                if orders > 0 else Decimal("0")
            )

            metrics = {
                "revenue": revenue,
                "cost": cost,
                "profitability": profitability.quantize(
                    Decimal("0.01")
                ),
                "avg_check": avg_check.quantize(
                    Decimal("0.01")
                ),
            }

            # BR-08: обновление KPI без дубликатов
            for name, value in metrics.items():
                repo.upsert_metric(month, name, value)

            return metrics