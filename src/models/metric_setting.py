from __future__ import annotations

from typing import TYPE_CHECKING, List

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.models.kpi import Kpi


class MetricSetting(Base):
    """Настройка метрики: код, формула, признак активности."""

    __tablename__ = "metric_settings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    metric_name: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    formula: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    kpis: Mapped[List["Kpi"]] = relationship(back_populates="metric")

    def __repr__(self) -> str:
        return f"MetricSetting(id={self.id!r}, metric_name={self.metric_name!r})"
