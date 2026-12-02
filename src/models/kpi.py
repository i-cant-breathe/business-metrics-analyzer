from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.models.metric_setting import MetricSetting


class Kpi(Base):
    """Рассчитанный месячный KPI (кэш результатов расчёта)."""

    __tablename__ = "kpi"
    __table_args__ = (
        # Одна метрика за один месяц — одна актуальная запись
        UniqueConstraint("period", "metric_id", name="uq_kpi_period_metric"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # Первый день месяца, за который рассчитан KPI (например, 2026-01-01)
    period: Mapped[date] = mapped_column(Date, nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    metric_id: Mapped[int] = mapped_column(
        ForeignKey("metric_settings.id"), nullable=False
    )

    metric: Mapped["MetricSetting"] = relationship(back_populates="kpis")

    def __repr__(self) -> str:
        return f"Kpi(id={self.id!r}, period={self.period!r}, value={self.value!r})"
