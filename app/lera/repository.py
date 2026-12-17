"""Паттерн Repository на SQLAlchemy."""
from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.lera.models import KpiMetric, Product, Sale

T = TypeVar("T")


class SqlRepository(Generic[T]):
    model: type

    def __init__(self, session: Session):
        self.session = session

    def add(self, entity: T) -> T:
        self.session.add(entity)
        self.session.flush()
        return entity

    def get(self, entity_id: int) -> T | None:
        return self.session.get(self.model, entity_id)

    def list(self) -> list[T]:
        return list(self.session.scalars(select(self.model).order_by(self.model.id)))

    def delete(self, entity: T) -> None:
        self.session.delete(entity)
        self.session.flush()


class ProductRepository(SqlRepository[Product]):
    model = Product

    def get_by_sku(self, sku: str) -> Product | None:
        return self.session.scalars(select(Product).where(Product.sku == sku)).first()


class SaleRepository(SqlRepository[Sale]):
    model = Sale


class KpiRepository(SqlRepository[KpiMetric]):
    model = KpiMetric

    def get_by_manager_period(self, manager_name: str, period: str) -> KpiMetric | None:
        return self.session.scalars(
            select(KpiMetric).where(
                KpiMetric.manager_name == manager_name, KpiMetric.period == period
            )
        ).first()
