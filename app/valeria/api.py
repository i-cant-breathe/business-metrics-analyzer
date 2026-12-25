from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.valeria.currency_client import AsyncCurrencyClient
from app.valeria.exceptions import KpiError, RatesUnavailableError
from app.valeria.jobs import JobStore, run_job
from app.valeria.schemas import KpiRequest
from app.valeria.service import calculate

app = FastAPI(title="Business Metrics Analyzer — KPI (Валерия: async + BackgroundTasks)")
_store = JobStore()


def get_store() -> JobStore:
    return _store


def get_client_factory():
    return AsyncCurrencyClient  # вызывается без аргументов -> async context manager


@app.exception_handler(KpiError)
async def kpi_error(request: Request, exc: KpiError):
    return JSONResponse(status_code=422, content={"error": type(exc).__name__, "detail": str(exc)})


@app.exception_handler(RatesUnavailableError)
async def rates_error(request: Request, exc: RatesUnavailableError):
    return JSONResponse(status_code=503, content={"error": "rates_unavailable", "detail": str(exc)})


@app.post("/kpi/calculate")
async def calculate_now(request: KpiRequest, factory=Depends(get_client_factory)):
    async with factory() as client:
        return await calculate(request, client)


@app.post("/kpi/jobs", status_code=202)
async def start_job(
    request: KpiRequest,
    background: BackgroundTasks,
    store: JobStore = Depends(get_store),
    factory=Depends(get_client_factory),
):
    job = store.create()
    background.add_task(run_job, store, job.id, request, factory)
    return {"task_id": job.id, "status": job.status}


@app.get("/kpi/jobs/{task_id}")
async def job_status(task_id: str, store: JobStore = Depends(get_store)):
    job = store.get(task_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Задание не найдено")
    body = {"task_id": job.id, "status": job.status}
    if job.result is not None:
        body["result"] = job.result
    if job.error:
        body["error"] = job.error
    return body
