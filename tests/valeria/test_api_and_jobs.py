"""API на httpx.AsyncClient + ASGITransport; HTTP к сервису курсов мокается respx."""
import httpx
import pytest
import respx

from app.valeria import api
from app.valeria.currency_client import AsyncCurrencyClient
from app.valeria.jobs import JobStore, run_job
from app.valeria.schemas import KpiRequest

BASE = "https://rates.test/v6"
PAYLOAD = {
    "sales": [
        {"id": 1, "manager": "Иванов", "amount": "1000", "currency": "USD"},
        {"id": 2, "manager": "Иванов", "amount": "10", "currency": "EUR"},
        {"id": 3, "manager": "Иванов", "amount": "5", "currency": "EUR", "status": "cancelled"},
    ],
    "plans": {"Иванов": "100000"},
}


def factory():
    return AsyncCurrencyClient(base_url=BASE, attempts=2, wait_multiplier=0)


def mock_rates():
    respx.get(f"{BASE}/latest/USD").respond(200, json={"result": "success", "rates": {"RUB": 80}})
    respx.get(f"{BASE}/latest/EUR").respond(200, json={"result": "success", "rates": {"RUB": 100}})


@pytest.fixture
def store():
    s = JobStore()
    api.app.dependency_overrides[api.get_store] = lambda: s
    api.app.dependency_overrides[api.get_client_factory] = lambda: factory
    yield s
    api.app.dependency_overrides.clear()


@pytest.fixture
async def http(store):
    transport = httpx.ASGITransport(app=api.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://app") as c:
        yield c


@respx.mock
async def test_calculate_gathers_rates(http):
    mock_rates()
    r = await http.post("/kpi/calculate", json=PAYLOAD)
    row = r.json()[0]
    assert r.status_code == 200
    assert row["revenue"] == "81000.00" and row["achievement_pct"] == "81.00"
    assert row["bonus"] == "2430.00" and row["sales_excluded"] == 1


@respx.mock
async def test_rates_down_is_503(http):
    respx.get(f"{BASE}/latest/USD").respond(500)
    respx.get(f"{BASE}/latest/EUR").respond(500)
    r = await http.post("/kpi/calculate", json=PAYLOAD)
    assert r.status_code == 503 and r.json()["error"] == "rates_unavailable"


async def test_business_error_is_422(http):
    r = await http.post("/kpi/calculate", json={"sales": [], "plans": {"A": "0"}})
    assert r.status_code == 422 and r.json()["error"] == "InvalidPlanError"


@respx.mock
async def test_background_job_success(http, store):
    mock_rates()
    started = await http.post("/kpi/jobs", json=PAYLOAD)
    assert started.status_code == 202
    task_id = started.json()["task_id"]
    # ASGITransport ждёт завершения BackgroundTasks, поэтому задание уже выполнено
    status = (await http.get(f"/kpi/jobs/{task_id}")).json()
    assert status["status"] == "SUCCESS" and status["result"][0]["revenue"] == "81000.00"


@respx.mock
async def test_background_job_failure_is_recorded(http):
    respx.get(f"{BASE}/latest/USD").respond(503)
    respx.get(f"{BASE}/latest/EUR").respond(503)
    task_id = (await http.post("/kpi/jobs", json=PAYLOAD)).json()["task_id"]
    status = (await http.get(f"/kpi/jobs/{task_id}")).json()
    assert status["status"] == "FAILED" and "RatesUnavailableError" in status["error"]
    assert "result" not in status


async def test_background_job_business_error(http):
    bad = {"sales": [], "plans": {"A": "-5"}}
    task_id = (await http.post("/kpi/jobs", json=bad)).json()["task_id"]
    status = (await http.get(f"/kpi/jobs/{task_id}")).json()
    assert status["status"] == "FAILED" and "InvalidPlanError" in status["error"]


async def test_unknown_job_404(http):
    assert (await http.get("/kpi/jobs/nope")).status_code == 404


async def test_run_job_state_transitions_and_unexpected_error():
    store = JobStore()
    job = store.create()
    assert job.status == "PENDING"

    class Boom:
        async def __aenter__(self): raise RuntimeError("секрет")
        async def __aexit__(self, *a): return False

    await run_job(store, job.id, KpiRequest.model_validate(PAYLOAD), Boom)
    assert job.status == "FAILED" and "секрет" not in job.error
