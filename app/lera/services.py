"""Сервисный слой Product / Sale / KpiMetric."""
from datetime import date
from typing import Callable

from sqlalchemy.exc import IntegrityError

from app.lera import domain
from app.lera.exceptions import ConflictError, NotFoundError
from app.lera.models import KpiMetric, Product, Sale
from app.lera.schemas import (
    KpiCreate, KpiUpdate, ProductCreate, ProductUpdate, SaleCreate, SaleUpdate,
)


def _db_conflict(e: IntegrityError) -> ConflictError:
    return ConflictError(f"Нарушено ограничение БД: {e.orig}")


class ProductService:
    def __init__(self, uow_factory: Callable):
        self.uow_factory = uow_factory

    def create(self, data: ProductCreate) -> Product:
        with self.uow_factory() as uow:
            if uow.products.get_by_sku(data.sku):
                raise ConflictError(f"Товар с SKU {data.sku} уже существует")
            try:
                product = uow.products.add(Product(**data.model_dump()))
            except IntegrityError as e:
                raise _db_conflict(e) from e
            uow.commit()
            return product

    def get(self, product_id: int) -> Product:
        with self.uow_factory() as uow:
            product = uow.products.get(product_id)
            if product is None:
                raise NotFoundError(f"Товар {product_id} не найден")
            return product

    def list(self) -> list[Product]:
        with self.uow_factory() as uow:
            return uow.products.list()

    def update(self, product_id: int, data: ProductUpdate) -> Product:
        changes = data.model_dump(exclude_unset=True)
        with self.uow_factory() as uow:
            product = uow.products.get(product_id)
            if product is None:
                raise NotFoundError(f"Товар {product_id} не найден")
            if "price" in changes:
                domain.check_price_change(product.price, changes["price"])
            for key, value in changes.items():
                setattr(product, key, value)
            uow.commit()
            return product

    def delete(self, product_id: int) -> None:
        with self.uow_factory() as uow:
            product = uow.products.get(product_id)
            if product is None:
                raise NotFoundError(f"Товар {product_id} не найден")
            uow.products.delete(product)
            uow.commit()


class SaleService:
    def __init__(self, uow_factory: Callable, today: Callable[[], date] = date.today):
        self.uow_factory = uow_factory
        self.today = today

    def create(self, data: SaleCreate) -> Sale:
        domain.check_sale_fields(data.sold_at, data.status, self.today())
        with self.uow_factory() as uow:
            product = uow.products.get_by_sku(data.product_sku)
            domain.check_sale_product(
                product is not None, bool(product and product.is_active), data.product_sku
            )
            try:
                sale = uow.sales.add(Sale(**data.model_dump()))
            except IntegrityError as e:
                raise _db_conflict(e) from e
            uow.commit()
            return sale

    def get(self, sale_id: int) -> Sale:
        with self.uow_factory() as uow:
            sale = uow.sales.get(sale_id)
            if sale is None:
                raise NotFoundError(f"Продажа {sale_id} не найдена")
            return sale

    def list(self) -> list[Sale]:
        with self.uow_factory() as uow:
            return uow.sales.list()

    def update(self, sale_id: int, data: SaleUpdate) -> Sale:
        changes = data.model_dump(exclude_unset=True)
        with self.uow_factory() as uow:
            sale = uow.sales.get(sale_id)
            if sale is None:
                raise NotFoundError(f"Продажа {sale_id} не найдена")
            if "status" in changes:
                domain.check_transition(sale.status, changes["status"])
            for key, value in changes.items():
                setattr(sale, key, value)
            domain.check_sale_fields(sale.sold_at, sale.status, self.today())
            uow.commit()
            return sale

    def delete(self, sale_id: int) -> None:
        with self.uow_factory() as uow:
            sale = uow.sales.get(sale_id)
            if sale is None:
                raise NotFoundError(f"Продажа {sale_id} не найдена")
            uow.sales.delete(sale)
            uow.commit()


class KpiService:
    def __init__(self, uow_factory: Callable, today: Callable[[], date] = date.today):
        self.uow_factory = uow_factory
        self.today = today

    def create(self, data: KpiCreate) -> KpiMetric:
        domain.check_kpi_period(data.period, self.today())
        with self.uow_factory() as uow:
            if uow.kpis.get_by_manager_period(data.manager_name, data.period):
                raise ConflictError(f"KPI для {data.manager_name} за {data.period} уже существует")
            kpi = uow.kpis.add(KpiMetric(**data.model_dump()))
            uow.commit()
            return kpi

    def get(self, kpi_id: int) -> KpiMetric:
        with self.uow_factory() as uow:
            kpi = uow.kpis.get(kpi_id)
            if kpi is None:
                raise NotFoundError(f"KPI {kpi_id} не найден")
            return kpi

    def list(self) -> list[KpiMetric]:
        with self.uow_factory() as uow:
            return uow.kpis.list()

    def update(self, kpi_id: int, data: KpiUpdate) -> KpiMetric:
        with self.uow_factory() as uow:
            kpi = uow.kpis.get(kpi_id)
            if kpi is None:
                raise NotFoundError(f"KPI {kpi_id} не найден")
            for key, value in data.model_dump(exclude_unset=True).items():
                setattr(kpi, key, value)
            uow.commit()
            return kpi

    def delete(self, kpi_id: int) -> None:
        with self.uow_factory() as uow:
            kpi = uow.kpis.get(kpi_id)
            if kpi is None:
                raise NotFoundError(f"KPI {kpi_id} не найден")
            uow.kpis.delete(kpi)
            uow.commit()
