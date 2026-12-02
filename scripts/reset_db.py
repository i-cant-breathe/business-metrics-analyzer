"""Очистка всех таблиц данных перед повторным наполнением.

Запуск из корня проекта:  python scripts/reset_db.py
Таблица alembic_version не затрагивается, схема остаётся прежней.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import delete  # noqa: E402

from src.database import SessionLocal, engine  # noqa: E402
from src.models import Kpi, MetricSetting, Product, Report, Sale, User  # noqa: E402


def main() -> None:
    engine.echo = False
    session = SessionLocal()
    try:
        # Порядок: сначала дочерние таблицы, затем родительские (целостность FK)
        for model in (Report, Kpi, Sale, MetricSetting, Product, User):
            deleted = session.execute(delete(model)).rowcount
            print(f"{model.__tablename__}: удалено {deleted}")
        session.commit()
    finally:
        session.close()


if __name__ == "__main__":
    main()
