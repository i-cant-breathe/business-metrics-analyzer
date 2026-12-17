"""HTTP-слой. D2b (Лера): ошибки обрабатывает middleware, а не exception_handler."""
from fastapi import APIRouter, Depends, FastAPI

from app.core.database import make_session_factory
from app.lera.middleware import ErrorMappingMiddleware
from app.lera.models import Base
from app.lera.schemas import (
    KpiCreate, KpiRead, KpiUpdate, ProductCreate, ProductRead, ProductUpdate,
    SaleCreate, SaleRead, SaleUpdate,
)
from app.lera.services import KpiService, ProductService, SaleService
from app.lera.uow import UnitOfWork

_state: dict = {}


def get_uow_factory():
    if "factory" not in _state:
        factory = make_session_factory(
            "sqlite:///./lera.db", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(factory.kw["bind"])
        _state["factory"] = factory
    return lambda: UnitOfWork(_state["factory"])


def product_service(factory=Depends(get_uow_factory)) -> ProductService:
    return ProductService(factory)


def sale_service(factory=Depends(get_uow_factory)) -> SaleService:
    return SaleService(factory)


def kpi_service(factory=Depends(get_uow_factory)) -> KpiService:
    return KpiService(factory)


router = APIRouter()


@router.post("/products", response_model=ProductRead, status_code=201)
def create_product(data: ProductCreate, svc: ProductService = Depends(product_service)):
    return svc.create(data)


@router.get("/products", response_model=list[ProductRead])
def list_products(svc: ProductService = Depends(product_service)):
    return svc.list()


@router.get("/products/{item_id}", response_model=ProductRead)
def get_product(item_id: int, svc: ProductService = Depends(product_service)):
    return svc.get(item_id)


@router.patch("/products/{item_id}", response_model=ProductRead)
def update_product(item_id: int, data: ProductUpdate, svc: ProductService = Depends(product_service)):
    return svc.update(item_id, data)


@router.delete("/products/{item_id}", status_code=204)
def delete_product(item_id: int, svc: ProductService = Depends(product_service)):
    svc.delete(item_id)


@router.post("/sales", response_model=SaleRead, status_code=201)
def create_sale(data: SaleCreate, svc: SaleService = Depends(sale_service)):
    return svc.create(data)


@router.get("/sales", response_model=list[SaleRead])
def list_sales(svc: SaleService = Depends(sale_service)):
    return svc.list()


@router.get("/sales/{item_id}", response_model=SaleRead)
def get_sale(item_id: int, svc: SaleService = Depends(sale_service)):
    return svc.get(item_id)


@router.patch("/sales/{item_id}", response_model=SaleRead)
def update_sale(item_id: int, data: SaleUpdate, svc: SaleService = Depends(sale_service)):
    return svc.update(item_id, data)


@router.delete("/sales/{item_id}", status_code=204)
def delete_sale(item_id: int, svc: SaleService = Depends(sale_service)):
    svc.delete(item_id)


@router.post("/kpi", response_model=KpiRead, status_code=201)
def create_kpi(data: KpiCreate, svc: KpiService = Depends(kpi_service)):
    return svc.create(data)


@router.get("/kpi", response_model=list[KpiRead])
def list_kpi(svc: KpiService = Depends(kpi_service)):
    return svc.list()


@router.get("/kpi/{item_id}", response_model=KpiRead)
def get_kpi(item_id: int, svc: KpiService = Depends(kpi_service)):
    return svc.get(item_id)


@router.patch("/kpi/{item_id}", response_model=KpiRead)
def update_kpi(item_id: int, data: KpiUpdate, svc: KpiService = Depends(kpi_service)):
    return svc.update(item_id, data)


@router.delete("/kpi/{item_id}", status_code=204)
def delete_kpi(item_id: int, svc: KpiService = Depends(kpi_service)):
    svc.delete(item_id)


def create_app() -> FastAPI:
    app = FastAPI(title="Business Metrics Analyzer — Sale, Product, KPI (Лера)")
    app.add_middleware(ErrorMappingMiddleware)
    app.include_router(router)
    return app


app = create_app()
