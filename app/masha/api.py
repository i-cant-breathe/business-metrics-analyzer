from fastapi import FastAPI, HTTPException

from app.masha.celery_app import celery_app
from app.masha.tasks import recalculate_kpi
from app.masha.services import month_bounds
from app.masha.exceptions import ValidationError

app = FastAPI(title="Business Metrics Analyzer — Masha")


@app.post("/kpi/recalculate/{month}", status_code=202)
def recalculate(month: str):
    try:
        month_bounds(month)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422, detail=str(exc)
        ) from exc

    task = recalculate_kpi.delay(month)
    return {"task_id": task.id}


@app.get("/tasks/{task_id}")
def task_status(task_id: str):
    result = celery_app.AsyncResult(task_id)

    return {
        "status": result.status,
        "result": result.result if result.successful() else None,
    }