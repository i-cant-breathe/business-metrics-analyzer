"""D5b (Валерия): фоновые задачи на FastAPI BackgroundTasks + in-memory хранилище."""
import uuid
from dataclasses import dataclass, field
from typing import Callable

from app.valeria.exceptions import KpiError, RatesUnavailableError
from app.valeria.schemas import KpiRequest
from app.valeria.service import calculate


@dataclass
class Job:
    id: str
    status: str = "PENDING"  # PENDING -> RUNNING -> SUCCESS | FAILED
    result: list[dict] | None = None
    error: str | None = None


@dataclass
class JobStore:
    """Хранилище заданий в памяти процесса (теряется при рестарте — осознанный компромисс)."""

    jobs: dict[str, Job] = field(default_factory=dict)

    def create(self) -> Job:
        job = Job(id=uuid.uuid4().hex)
        self.jobs[job.id] = job
        return job

    def get(self, job_id: str) -> Job | None:
        return self.jobs.get(job_id)


async def run_job(store: JobStore, job_id: str, request: KpiRequest, client_factory: Callable) -> None:
    job = store.jobs[job_id]
    job.status = "RUNNING"
    try:
        async with client_factory() as client:
            job.result = await calculate(request, client)
        job.status = "SUCCESS"
    except (KpiError, RatesUnavailableError) as e:
        job.status, job.error = "FAILED", f"{type(e).__name__}: {e}"
    except Exception as e:  # noqa: BLE001 — задание не должно «зависнуть» в RUNNING
        job.status, job.error = "FAILED", f"Внутренняя ошибка: {type(e).__name__}"
