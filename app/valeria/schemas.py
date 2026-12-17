from decimal import Decimal

from pydantic import BaseModel, Field

from app.valeria.kpi import SaleRecord


class SaleIn(BaseModel):
    id: int
    manager: str = Field(min_length=1)
    amount: Decimal
    currency: str = Field(default="RUB", min_length=3, max_length=3)
    status: str = "completed"

    def to_record(self) -> SaleRecord:
        return SaleRecord(self.id, self.manager, self.amount, self.currency.upper(), self.status)


class KpiRequest(BaseModel):
    sales: list[SaleIn]
    plans: dict[str, Decimal]
