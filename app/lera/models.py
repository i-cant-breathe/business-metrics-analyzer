"""ORM-модели Product, Sale и KpiMetric (уровень 3 валидации — CheckConstraint)."""
from datetime import date
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Numeric, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

SALE_STATUSES = ("new", "completed", "cancelled", "refunded")


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price > 0", name="ck_products_price_positive"),
        CheckConstraint("length(sku) >= 3", name="ck_products_sku_len"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(60), default="general")
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Sale(Base):
    __tablename__ = "sales"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_sales_amount_positive"),
        CheckConstraint("quantity > 0", name="ck_sales_quantity_positive"),
        CheckConstraint(
            "status IN ('new','completed','cancelled','refunded')", name="ck_sales_status"
        ),
        CheckConstraint("length(currency) = 3", name="ck_sales_currency_len"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_sku: Mapped[str] = mapped_column(String(32))
    manager_name: Mapped[str] = mapped_column(String(120))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="RUB")
    quantity: Mapped[int] = mapped_column(default=1)
    sold_at: Mapped[date]
    status: Mapped[str] = mapped_column(String(20), default="new")


class KpiMetric(Base):
    __tablename__ = "kpi_metrics"
    __table_args__ = (
        CheckConstraint("plan > 0", name="ck_kpi_plan_positive"),
        CheckConstraint("fact >= 0", name="ck_kpi_fact_non_negative"),
        UniqueConstraint("manager_name", "period", name="uq_kpi_manager_period"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    manager_name: Mapped[str] = mapped_column(String(120))
    period: Mapped[str] = mapped_column(String(7))  # YYYY-MM
    plan: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    fact: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
