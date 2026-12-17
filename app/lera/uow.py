"""Unit of Work: одна транзакция на сценарий."""
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.lera.exceptions import ConflictError
from app.lera.repository import KpiRepository, ProductRepository, SaleRepository


class UnitOfWork:
    def __init__(self, session_factory: sessionmaker):
        self._factory = session_factory

    def __enter__(self) -> "UnitOfWork":
        self.session: Session = self._factory()
        self.products = ProductRepository(self.session)
        self.sales = SaleRepository(self.session)
        self.kpis = KpiRepository(self.session)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is not None:
            self.session.rollback()
        self.session.close()

    def commit(self) -> None:
        try:
            self.session.commit()
        except IntegrityError as e:
            self.session.rollback()
            raise ConflictError(f"Нарушено ограничение БД: {e.orig}") from e
