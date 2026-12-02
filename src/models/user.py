from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import CheckConstraint, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.models.report import Report
    from src.models.sale import Sale


class User(Base):
    """Учётная запись пользователя системы."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('director', 'manager', 'analyst', 'admin')",
            name="ck_users_role",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(12), nullable=False)
    department: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    # Продажи, закреплённые за менеджером
    sales: Mapped[List["Sale"]] = relationship(back_populates="manager")
    # Отчёты, созданные пользователем
    reports: Mapped[List["Report"]] = relationship(back_populates="creator")

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, username={self.username!r}, role={self.role!r})"
