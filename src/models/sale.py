from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Date, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.models.product import Product
    from src.models.user import User


class Sale(Base):
    """Запись о продажах — исходные данные для расчёта KPI."""

    __tablename__ = "sales"
    __table_args__ = (
        CheckConstraint("revenue >= 0", name="ck_sales_revenue_non_negative"),
        CheckConstraint("cost >= 0", name="ck_sales_cost_non_negative"),
        CheckConstraint("orders_count >= 0", name="ck_sales_orders_non_negative"),
        CheckConstraint(
            "visits_count IS NULL OR visits_count >= 0",
            name="ck_sales_visits_non_negative",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # Месяц определяется из sale_date, отдельного поля month нет (3НФ)
    sale_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    revenue: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    cost: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    orders_count: Mapped[int] = mapped_column(nullable=False)
    visits_count: Mapped[Optional[int]] = mapped_column(nullable=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    manager_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    product: Mapped["Product"] = relationship(back_populates="sales")
    manager: Mapped["User"] = relationship(back_populates="sales")

    def __repr__(self) -> str:
        return (
            f"Sale(id={self.id!r}, sale_date={self.sale_date!r}, "
            f"revenue={self.revenue!r})"
        )
