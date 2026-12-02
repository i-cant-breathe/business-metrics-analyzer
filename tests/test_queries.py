from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.database import Base
from src.models import Kpi, MetricSetting, Product, Sale, User
from src.queries import (
    get_kpi_dashboard,
    get_kpi_values,
    get_revenue_by_category,
    get_revenue_by_manager,
    get_sales_by_month,
    get_sales_with_manager_and_product,
    get_top_products,
    get_total_revenue,
    month_bounds,
)


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(engine)


@pytest.fixture
def data(session):
    """2 менеджера, 2 товара; 3 продажи в январе 2026 (+ граничные даты) и 2 вне января."""
    m1 = User(username="mgr1", email="mgr1@example.com", password_hash="x", role="manager")
    m2 = User(username="mgr2", email="mgr2@example.com", password_hash="x", role="manager")
    p1 = Product(name="Ноутбук", category="Электроника", price=Decimal("50000"))
    p2 = Product(name="Футболка", category="Одежда", price=Decimal("1000"))
    session.add_all([m1, m2, p1, p2])
    session.commit()

    def sale(d, revenue, cost, orders, visits, manager, product):
        return Sale(
            sale_date=d,
            revenue=Decimal(revenue),
            cost=Decimal(cost),
            orders_count=orders,
            visits_count=visits,
            manager_id=manager.id,
            product_id=product.id,
        )

    session.add_all(
        [
            sale(date(2026, 1, 31), "1000.00", "700.00", 5, 50, m1, p1),  # последний день месяца
            sale(date(2026, 1, 1), "3000.00", "1800.00", 10, 100, m2, p1),  # первый день месяца
            sale(date(2026, 1, 15), "500.00", "300.00", 5, None, m1, p2),  # нет данных о посещениях
            sale(date(2026, 2, 1), "9999.00", "1.00", 1, 10, m1, p2),  # следующий месяц
            sale(date(2025, 12, 31), "7777.00", "1.00", 1, 10, m1, p2),  # предыдущий месяц
        ]
    )
    session.commit()
    return {"m1": m1, "m2": m2, "p1": p1, "p2": p2}


def test_month_bounds():
    assert month_bounds("2026-01") == (date(2026, 1, 1), date(2026, 2, 1))
    assert month_bounds("2026-12") == (date(2026, 12, 1), date(2027, 1, 1))


def test_get_total_revenue(session, data):
    assert get_total_revenue(session, "2026-01") == Decimal("4500.00")


def test_get_total_revenue_empty_month(session, data):
    assert get_total_revenue(session, "2030-01") == Decimal("0.00")


def test_get_sales_by_month_boundaries_and_order(session, data):
    sales = get_sales_by_month(session, "2026-01")
    assert [s.sale_date for s in sales] == [date(2026, 1, 1), date(2026, 1, 15), date(2026, 1, 31)]


def test_get_sales_with_manager_and_product(session, data):
    rows = get_sales_with_manager_and_product(session, "2026-01")
    assert len(rows) == 3
    sale, username, product_name = rows[0]
    assert sale.sale_date == date(2026, 1, 1)
    assert username == "mgr2"
    assert product_name == "Ноутбук"


def test_get_kpi_dashboard(session, data):
    dash = get_kpi_dashboard(session, "2026-01")
    assert dash["total_revenue"] == Decimal("4500.00")
    assert dash["total_cost"] == Decimal("2800.00")
    assert dash["total_orders"] == 20
    assert dash["avg_check"] == Decimal("225")  # 4500 / 20
    assert round(dash["profitability"], 2) == Decimal("37.78")  # (4500-2800)/4500*100
    # конверсия только по продажам с visits_count: (5+10) / (50+100) * 100 = 10
    assert dash["conversion"] == Decimal("10")


def test_get_kpi_dashboard_empty_month(session, data):
    dash = get_kpi_dashboard(session, "2030-01")
    assert dash["total_revenue"] == Decimal("0.00")
    assert dash["total_orders"] == 0
    assert dash["avg_check"] == Decimal("0.00")
    assert dash["profitability"] == Decimal("0.00")
    assert dash["conversion"] is None


def test_get_revenue_by_manager(session, data):
    assert get_revenue_by_manager(session, "2026-01") == [
        ("mgr2", Decimal("3000.00")),
        ("mgr1", Decimal("1500.00")),
    ]


def test_get_revenue_by_category(session, data):
    assert dict(get_revenue_by_category(session, "2026-01")) == {
        "Электроника": Decimal("4000.00"),
        "Одежда": Decimal("500.00"),
    }


def test_get_top_products_limit(session, data):
    assert get_top_products(session, "2026-01", limit=1) == [("Ноутбук", Decimal("4000.00"))]


def test_get_kpi_values(session):
    revenue = MetricSetting(metric_name="revenue", formula="SUM(revenue)", is_active=True)
    session.add(revenue)
    session.commit()
    session.add_all(
        [
            Kpi(period=date(2026, 1, 1), metric_id=revenue.id, value=Decimal("4500")),
            Kpi(period=date(2026, 2, 1), metric_id=revenue.id, value=Decimal("1")),
        ]
    )
    session.commit()
    assert get_kpi_values(session, "2026-01") == [("revenue", Decimal("4500"))]
