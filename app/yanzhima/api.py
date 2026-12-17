"""HTTP-слой. D2 (Янжима): обработка исключений через FastAPI exception_handler."""
from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.database import make_session_factory
from app.yanzhima.exceptions import AppError
from app.yanzhima.models import Base
from app.yanzhima.schemas import (
    KpiCreate, KpiRead, KpiUpdate, ProductCreate, ProductRead, ProductUpdate,
    SaleCreate, SaleRead, SaleUpdate,
)
from app.yanzhima.services import KpiService, ProductService, SaleService
from app.yanzhima.uow import UnitOfWork

_state: dict = {}


def get_uow_factory():
    if "factory" not in _state:
        factory = make_session_factory(
            "sqlite:///./yanzhima.db", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(factory.kw["bind"])
        _state["factory"] = factory
    return lambda: UnitOfWork(_state["factory"])


def sale_service(factory=Depends(get_uow_factory)) -> SaleService:
    return SaleService(factory)


def product_service(factory=Depends(get_uow_factory)) -> ProductService:
    return ProductService(factory)


def kpi_service(factory=Depends(get_uow_factory)) -> KpiService:
    return KpiService(factory)


router = APIRouter()


@router.post("/sales", response_model=SaleRead, status_code=201)
def create_sale(data: SaleCreate, svc: SaleService = Depends(sale_service)):
    return svc.create(data)


@router.get("/sales", response_model=list[SaleRead])
def list_sales(svc: SaleService = Depends(sale_service)):
    return svc.list()


@router.get("/sales/{sale_id}", response_model=SaleRead)
def get_sale(sale_id: int, svc: SaleService = Depends(sale_service)):
    return svc.get(sale_id)


@router.patch("/sales/{sale_id}", response_model=SaleRead)
def update_sale(sale_id: int, data: SaleUpdate, svc: SaleService = Depends(sale_service)):
    return svc.update(sale_id, data)


@router.delete("/sales/{sale_id}", status_code=204)
def delete_sale(sale_id: int, svc: SaleService = Depends(sale_service)):
    svc.delete(sale_id)


@router.post("/products", response_model=ProductRead, status_code=201)
def create_product(data: ProductCreate, svc: ProductService = Depends(product_service)):
    return svc.create(data)


@router.get("/products", response_model=list[ProductRead])
def list_products(svc: ProductService = Depends(product_service)):
    return svc.list()


@router.get("/products/{product_id}", response_model=ProductRead)
def get_product(product_id: int, svc: ProductService = Depends(product_service)):
    return svc.get(product_id)


@router.patch("/products/{product_id}", response_model=ProductRead)
def update_product(product_id: int, data: ProductUpdate, svc: ProductService = Depends(product_service)):
    return svc.update(product_id, data)


@router.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int, svc: ProductService = Depends(product_service)):
    svc.delete(product_id)


@router.post("/kpi", response_model=KpiRead, status_code=201)
def create_kpi(data: KpiCreate, svc: KpiService = Depends(kpi_service)):
    return svc.create(data)


@router.get("/kpi", response_model=list[KpiRead])
def list_kpi(svc: KpiService = Depends(kpi_service)):
    return svc.list()


@router.get("/kpi/{kpi_id}", response_model=KpiRead)
def get_kpi(kpi_id: int, svc: KpiService = Depends(kpi_service)):
    return svc.get(kpi_id)


@router.patch("/kpi/{kpi_id}", response_model=KpiRead)
def update_kpi(kpi_id: int, data: KpiUpdate, svc: KpiService = Depends(kpi_service)):
    return svc.update(kpi_id, data)


@router.delete("/kpi/{kpi_id}", status_code=204)
def delete_kpi(kpi_id: int, svc: KpiService = Depends(kpi_service)):
    svc.delete(kpi_id)


def register_exception_handlers(app: FastAPI) -> None:
    """Маппинг иерархии AppError -> HTTP-коды через exception_handler."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.http_status,
            content={"error": exc.code, "detail": exc.message},
        )


def create_app() -> FastAPI:
    app = FastAPI(title="Business Metrics Analyzer — Sale, Product, KPI (Янжима)")
    app.include_router(router)
    register_exception_handlers(app)
    return app


app = create_app()
