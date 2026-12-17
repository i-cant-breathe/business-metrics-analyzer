"""Уровень 1 валидации — формат (Pydantic v2)."""
import re
from datetime import date
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

_SKU = r"^[A-Za-z0-9\-_]+$"


class ProductCreate(BaseModel):
    sku: str = Field(min_length=3, max_length=32, pattern=_SKU)
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(default="general", min_length=1, max_length=60)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    is_active: bool = True

    @field_validator("sku")
    @classmethod
    def _sku_upper(cls, v: str) -> str:
        return v.upper()


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    category: Optional[str] = Field(default=None, min_length=1, max_length=60)
    price: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    is_active: Optional[bool] = None


class ProductRead(ProductCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SaleCreate(BaseModel):
    product_sku: str = Field(min_length=3, max_length=32, pattern=_SKU)
    manager_name: str = Field(min_length=1, max_length=120)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: str = Field(default="RUB", pattern=r"^[A-Za-z]{3}$")
    quantity: int = Field(default=1, gt=0)
    sold_at: date
    status: str = "new"

    @field_validator("product_sku", "currency")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.upper()


class SaleUpdate(BaseModel):
    manager_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    amount: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    quantity: Optional[int] = Field(default=None, gt=0)
    sold_at: Optional[date] = None
    status: Optional[str] = None


class SaleRead(SaleCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class KpiCreate(BaseModel):
    manager_name: str = Field(min_length=1, max_length=120)
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    plan: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    fact: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2)


class KpiUpdate(BaseModel):
    plan: Optional[Decimal] = Field(default=None, gt=0, max_digits=14, decimal_places=2)
    fact: Optional[Decimal] = Field(default=None, ge=0, max_digits=14, decimal_places=2)


class KpiRead(KpiCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
