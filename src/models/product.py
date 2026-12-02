from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import CheckConstraint, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.models.sale import Sale


class Product(Base):
    """Товар каталога."""

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_products_price_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(9, 2), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    sales: Mapped[List["Sale"]] = relationship(back_populates="product")

    def __repr__(self) -> str:
        return (
            f"Product(id={self.id!r}, name={self.name!r}, category={self.category!r})"
        )
