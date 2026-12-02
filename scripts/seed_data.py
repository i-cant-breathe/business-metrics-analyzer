"""Наполнение базы тестовыми данными (воспроизводимо: Faker.seed + random.seed).

Запуск из корня проекта:  python scripts/seed_data.py
Перед повторным запуском очистите таблицы:  python scripts/reset_db.py
Схема должна быть создана миграциями:  alembic upgrade head
"""
import random
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

# Чтобы работал `python scripts/seed_data.py` (импорт пакета src из корня проекта)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from faker import Faker  # noqa: E402
from sqlalchemy import func, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from src.database import SessionLocal, engine  # noqa: E402
from src.models import Kpi, MetricSetting, Product, Report, Sale, User  # noqa: E402
from src.queries import get_kpi_dashboard, month_bounds  # noqa: E402

SEED = 42
BASE_TIME = datetime(2026, 1, 1, 9, 0, 0)  # фиксированное время -> воспроизводимые timestamps

DEPARTMENTS = {
    "admin": "ИТ",
    "director": "Руководство",
    "analyst": "Аналитика",
    "manager": "Продажи",
}

fake = Faker("ru_RU")
Faker.seed(SEED)  # воспроизводимость Faker
random.seed(SEED)  # воспроизводимость random


def seed_users(session: Session, count: int = 10) -> list[User]:
    """Состав ролей детерминирован: 1 admin, 1 director, 2 analyst, остальные manager."""
    roles = ["admin", "director", "analyst", "analyst"]
    roles += ["manager"] * max(count - len(roles), 0)
    users = []
    for i in range(count):
        role = roles[i]
        users.append(
            User(
                username=fake.unique.user_name()[:32],
                email=fake.unique.email()[:80],
                password_hash=fake.sha256(),
                role=role,
                department=DEPARTMENTS[role],
                created_at=BASE_TIME + timedelta(minutes=i),
            )
        )
    session.add_all(users)
    session.commit()
    return users


def seed_products(session: Session, count: int = 20) -> list[Product]:
    categories = ["Электроника", "Одежда", "Продукты", "Бытовая химия", "Книги"]
    products = []
    for _ in range(count):
        products.append(
            Product(
                name=fake.catch_phrase()[:80],
                category=random.choice(categories),
                price=Decimal(str(round(random.uniform(100, 10000), 2))),
                description=fake.sentence(nb_words=8),
            )
        )
    session.add_all(products)
    session.commit()
    return products


def seed_metric_settings(session: Session) -> list[MetricSetting]:
    metrics = [
        MetricSetting(metric_name="revenue", formula="SUM(revenue)", is_active=True),
        MetricSetting(
            metric_name="profitability",
            formula="(revenue - cost) / revenue * 100",
            is_active=True,
        ),
        MetricSetting(metric_name="avg_check", formula="revenue / orders_count", is_active=True),
        MetricSetting(
            metric_name="conversion", formula="orders_count / visits_count * 100", is_active=True
        ),
    ]
    session.add_all(metrics)
    session.commit()
    return metrics


def seed_sales(
    session: Session,
    users: list[User],
    products: list[Product],
    count: int = 500,
) -> list[Sale]:
    managers = [u for u in users if u.role == "manager"]
    sales = []
    start_date = date(2026, 1, 1)
    for _ in range(count):
        sale_date = start_date + timedelta(days=random.randint(0, 180))
        revenue = Decimal(str(round(random.uniform(1000, 100000), 2)))
        cost = (revenue * Decimal(str(round(random.uniform(0.4, 0.9), 2)))).quantize(
            Decimal("0.01")
        )
        orders = random.randint(1, 20)
        # у ~20% продаж данных о посещениях нет (visits_count IS NULL)
        visits = orders * random.randint(3, 15) if random.random() > 0.2 else None
        sales.append(
            Sale(
                sale_date=sale_date,
                revenue=revenue,
                cost=cost,
                orders_count=orders,
                visits_count=visits,
                manager_id=random.choice(managers).id,
                product_id=random.choice(products).id,
            )
        )
    session.add_all(sales)
    session.commit()
    return sales


def seed_kpis(session: Session, metrics: list[MetricSetting]) -> int:
    """Считает KPI по каждому месяцу и кэширует их в таблице kpi (period = 1-е число месяца)."""
    first, last = session.execute(select(func.min(Sale.sale_date), func.max(Sale.sale_date))).one()
    ids = {m.metric_name: m.id for m in metrics if m.is_active}
    count = 0
    year, mon = first.year, first.month
    while date(year, mon, 1) <= last:
        month = f"{year:04d}-{mon:02d}"
        period, _ = month_bounds(month)
        dash = get_kpi_dashboard(session, month)
        values = {
            "revenue": dash["total_revenue"],
            "profitability": dash["profitability"],
            "avg_check": dash["avg_check"],
            "conversion": dash["conversion"],
        }
        for name, value in values.items():
            if name in ids and value is not None:
                session.add(
                    Kpi(
                        period=period,
                        metric_id=ids[name],
                        value=Decimal(value).quantize(Decimal("0.0001")),
                        calculated_at=BASE_TIME + timedelta(days=200),
                    )
                )
                count += 1
        year, mon = (year + 1, 1) if mon == 12 else (year, mon + 1)
    session.commit()
    return count


def seed_reports(session: Session, users: list[User]) -> int:
    authors = [u for u in users if u.role in ("analyst", "director")]
    types = ["kpi", "sales", "managers"]  # report_type: VARCHAR(10)
    reports = []
    for i, month in enumerate(["2026-01", "2026-02", "2026-03", "2026-04"]):
        report_type = types[i % len(types)]
        start, end = month_bounds(month)
        reports.append(
            Report(
                report_type=report_type,
                period_start=start,
                period_end=end - timedelta(days=1),
                file_path=f"reports/{month}_{report_type}.pdf",
                created_by=random.choice(authors).id,
                created_at=BASE_TIME + timedelta(days=30 * (i + 1)),
            )
        )
    session.add_all(reports)
    session.commit()
    return len(reports)


def main() -> None:
    engine.echo = False  # в скрипте не выводим весь SQL
    session = SessionLocal()
    try:
        if session.scalar(select(func.count()).select_from(User)):
            print("База уже содержит данные. Сначала выполните: python scripts/reset_db.py")
            return
        users = seed_users(session, count=10)
        products = seed_products(session, count=20)
        metrics = seed_metric_settings(session)
        sales = seed_sales(session, users, products, count=500)
        kpi_count = seed_kpis(session, metrics)
        report_count = seed_reports(session, users)
        print(
            f"Создано: пользователей – {len(users)}, товаров – {len(products)}, "
            f"метрик – {len(metrics)}, продаж – {len(sales)}, "
            f"KPI – {kpi_count}, отчётов – {report_count}"
        )
    finally:
        session.close()


if __name__ == "__main__":
    main()
