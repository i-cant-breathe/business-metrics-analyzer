"""Паттерн Unit of Work: одна транзакция на сценарий сервиса."""
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.yanzhima.exceptions import ConflictError
from app.yanzhima.repository import KpiRepository, ProductRepository, SaleRepository


class UnitOfWork:
    def __init__(self, session_factory: sessionmaker):
        self._factory = session_factory

    def __enter__(self) -> "UnitOfWork":
        self.session: Session = self._factory()
        self.sales = SaleRepository(self.session)
        self.kpis = KpiRepository(self.session)
        self.products = ProductRepository(self.session)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is not None:
            self.rollback()
        self.session.close()

    def commit(self) -> None:
        try:
            self.session.commit()
        except IntegrityError as e:
            self.rollback()
            raise ConflictError(f"Нарушено ограничение БД: {e.orig}") from e

    def rollback(self) -> None:
        self.session.rollback()
