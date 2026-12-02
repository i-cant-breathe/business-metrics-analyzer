"""Запросы к БД через select() и Session.execute() (SQLAlchemy 2.0).

В таблице sales нет колонки month (3НФ): месяц определяется по sale_date,
поэтому все запросы фильтруют по диапазону дат [первый день месяца; первый день
следующего месяца). Диапазон переносим между SQLite и PostgreSQL и использует
индекс ix_sales_sale_date.
"""
from datetime import date
from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from src.models import Kpi, MetricSetting, Product, Sale, User

ZERO = Decimal("0.00")


def month_bounds(month: str) -> tuple[date, date]:
    """'2026-01' -> (2026-01-01, 2026-02-01): начало месяца и начало следующего."""
    year, mon = map(int, month.split("-"))
    start = date(year, mon, 1)
    end = date(year + 1, 1, 1) if mon == 12 else date(year, mon + 1, 1)
    return start, end


def _in_month(month: str):
    start, end = month_bounds(month)
    return Sale.sale_date >= start, Sale.sale_date < end


def get_sales_by_month(session: Session, month: str) -> list[Sale]:
    """Возвращает все продажи за указанный месяц (формат YYYY-MM)."""
    stmt = select(Sale).where(*_in_month(month)).order_by(Sale.sale_date, Sale.id)
    return list(session.scalars(stmt).all())


def get_total_revenue(session: Session, month: str) -> Decimal:
    """Возвращает суммарную выручку за месяц."""
    stmt = select(func.sum(Sale.revenue)).where(*_in_month(month))
    result = session.execute(stmt).scalar()
    return Decimal(result) if result is not None else ZERO


def get_sales_with_manager_and_product(session: Session, month: str):
    """Продажи с логином менеджера и названием товара (JOIN): (Sale, username, name)."""
    stmt = (
        select(Sale, User.username, Product.name)
        .join(User, Sale.manager_id == User.id)
        .join(Product, Sale.product_id == Product.id)
        .where(*_in_month(month))
        .order_by(Sale.sale_date, Sale.id)
    )
    return session.execute(stmt).all()


def get_kpi_dashboard(session: Session, month: str) -> dict:
    """Агрегированный дашборд KPI за месяц.

    Конверсия считается только по продажам, где известно число посещений
    (visits_count IS NOT NULL); если данных о посещениях нет - None.
    """
    orders_with_visits = func.sum(
        case((Sale.visits_count.is_not(None), Sale.orders_count), else_=0)
    )
    stmt = select(
        func.sum(Sale.revenue).label("total_revenue"),
        func.sum(Sale.cost).label("total_cost"),
        func.sum(Sale.orders_count).label("total_orders"),
        orders_with_visits.label("orders_with_visits"),
        func.sum(Sale.visits_count).label("total_visits"),
    ).where(*_in_month(month))
    row = session.execute(stmt).one()

    total_revenue = Decimal(row.total_revenue) if row.total_revenue is not None else ZERO
    total_cost = Decimal(row.total_cost) if row.total_cost is not None else ZERO
    total_orders = int(row.total_orders or 0)
    total_visits = int(row.total_visits or 0)

    # Средний чек = выручка / число заказов
    avg_check = total_revenue / total_orders if total_orders else ZERO
    profitability = (
        (total_revenue - total_cost) / total_revenue * 100 if total_revenue > 0 else ZERO
    )
    conversion = (
        Decimal(int(row.orders_with_visits or 0)) / total_visits * 100
        if total_visits
        else None
    )
    return {
        "total_revenue": total_revenue,
        "total_cost": total_cost,
        "total_orders": total_orders,
        "avg_check": avg_check,
        "profitability": profitability,
        "conversion": conversion,
    }


def get_revenue_by_manager(session: Session, month: str) -> list[tuple[str, Decimal]]:
    """Выручка по менеджерам за месяц (GROUP BY), от большей к меньшей."""
    stmt = (
        select(User.username, func.sum(Sale.revenue).label("revenue"))
        .join(Sale, Sale.manager_id == User.id)
        .where(*_in_month(month))
        .group_by(User.id, User.username)
        .order_by(func.sum(Sale.revenue).desc())
    )
    return [(name, Decimal(rev)) for name, rev in session.execute(stmt).all()]


def get_revenue_by_category(session: Session, month: str) -> list[tuple[str, Decimal]]:
    """Выручка по категориям товаров за месяц (GROUP BY)."""
    stmt = (
        select(Product.category, func.sum(Sale.revenue).label("revenue"))
        .join(Sale, Sale.product_id == Product.id)
        .where(*_in_month(month))
        .group_by(Product.category)
        .order_by(func.sum(Sale.revenue).desc())
    )
    return [(cat, Decimal(rev)) for cat, rev in session.execute(stmt).all()]


def get_top_products(session: Session, month: str, limit: int = 5) -> list[tuple[str, Decimal]]:
    """Топ товаров по выручке за месяц."""
    stmt = (
        select(Product.name, func.sum(Sale.revenue).label("revenue"))
        .join(Sale, Sale.product_id == Product.id)
        .where(*_in_month(month))
        .group_by(Product.id, Product.name)
        .order_by(func.sum(Sale.revenue).desc())
        .limit(limit)
    )
    return [(name, Decimal(rev)) for name, rev in session.execute(stmt).all()]


def get_kpi_values(session: Session, month: str) -> list[tuple[str, Decimal]]:
    """Закэшированные KPI за месяц: (код метрики, значение). Период - 1-е число месяца."""
    period, _ = month_bounds(month)
    stmt = (
        select(MetricSetting.metric_name, Kpi.value)
        .join(Kpi, Kpi.metric_id == MetricSetting.id)
        .where(Kpi.period == period)
        .order_by(MetricSetting.metric_name)
    )
    return [(name, Decimal(value)) for name, value in session.execute(stmt).all()]
