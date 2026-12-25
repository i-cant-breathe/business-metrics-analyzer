"""Асинхронный клиент: respx мокает HTTP; проверяем retry и параллельность gather."""
import asyncio
from decimal import Decimal

import httpx
import pytest
import respx

from app.valeria.currency_client import AsyncCurrencyClient
from app.valeria.exceptions import RatesUnavailableError

BASE = "https://rates.test/v6"


def body(rub: float) -> dict:
    return {"result": "success", "rates": {"RUB": rub}}


@pytest.fixture
async def client():
    async with AsyncCurrencyClient(base_url=BASE, attempts=3, wait_multiplier=0) as c:
        yield c


@respx.mock
async def test_get_rate(client):
    respx.get(f"{BASE}/latest/USD").respond(200, json=body(80.5))
    assert await client.get_rate("USD") == Decimal("80.5")


async def test_base_currency_needs_no_request(client):
    with respx.mock:  # любой запрос упал бы: маршрутов нет
        assert await client.get_rate("RUB") == Decimal("1")


@respx.mock
async def test_retry_5xx_then_success(client):
    route = respx.get(f"{BASE}/latest/USD").mock(side_effect=[
        httpx.Response(502), httpx.Response(200, json=body(90)),
    ])
    assert await client.get_rate("USD") == Decimal("90")
    assert route.call_count == 2


@respx.mock
async def test_retry_on_transport_error(client):
    route = respx.get(f"{BASE}/latest/EUR").mock(side_effect=[
        httpx.ReadTimeout("t"), httpx.ReadTimeout("t"), httpx.Response(200, json=body(100)),
    ])
    assert await client.get_rate("EUR") == Decimal("100")
    assert route.call_count == 3


@respx.mock
async def test_exhausted_retries(client):
    route = respx.get(f"{BASE}/latest/USD").respond(500)
    with pytest.raises(RatesUnavailableError, match="3 попыток"):
        await client.get_rate("USD")
    assert route.call_count == 3


@respx.mock
async def test_4xx_not_retried(client):
    route = respx.get(f"{BASE}/latest/XXX").respond(404)
    with pytest.raises(RatesUnavailableError):
        await client.get_rate("XXX")
    assert route.call_count == 1


@respx.mock
@pytest.mark.parametrize("payload", [{"result": "error"}, {"result": "success", "rates": {}},
                                     {"result": "success", "rates": {"RUB": 0}}])
async def test_bad_payloads(client, payload):
    respx.get(f"{BASE}/latest/USD").respond(200, json=payload)
    with pytest.raises(RatesUnavailableError):
        await client.get_rate("USD")


@respx.mock
async def test_get_rates_runs_concurrently(client):
    in_flight = peak = 0

    async def slow(request):
        nonlocal in_flight, peak
        in_flight += 1
        peak = max(peak, in_flight)
        await asyncio.sleep(0.05)
        in_flight -= 1
        cur = request.url.path.rsplit("/", 1)[-1]
        return httpx.Response(200, json=body({"USD": 80, "EUR": 100, "CNY": 11}[cur]))

    respx.get(url__regex=rf"{BASE}/latest/\w+").mock(side_effect=slow)
    rates = await client.get_rates({"USD", "EUR", "CNY"})
    assert rates == {"CNY": Decimal("11"), "EUR": Decimal("100"), "USD": Decimal("80")}
    assert peak == 3  # все три запроса были в полёте одновременно


@respx.mock
async def test_get_rates_fails_if_one_currency_fails(client):
    respx.get(f"{BASE}/latest/USD").respond(200, json=body(80))
    respx.get(f"{BASE}/latest/EUR").respond(503)
    with pytest.raises(RatesUnavailableError):
        await client.get_rates({"USD", "EUR"})


async def test_get_rates_empty_set(client):
    assert await client.get_rates(set()) == {}
