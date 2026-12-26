from decimal import Decimal

import httpx
import pytest
import respx
from tenacity import wait_none

from app.masha.rate_client import RateClient
from app.masha.exceptions import ExternalServiceError


URL = f"{RateClient.BASE_URL}/USD"


@respx.mock
def test_get_rate_success():
    respx.get(URL).respond(200, json={
        "result": "success",
        "rates": {"RUB": 82.5}
    })

    assert RateClient().get_rate(
        "USD", "RUB"
    ) == Decimal("82.5")


@respx.mock
def test_retry_then_success(monkeypatch):
    monkeypatch.setattr(
        RateClient._request.retry, "wait", wait_none()
    )

    route = respx.get(URL).mock(side_effect=[
        httpx.ConnectError("Network error"),
        httpx.Response(200, json={
            "result": "success",
            "rates": {"RUB": 82.5}
        })
    ])

    assert RateClient().get_rate(
        "USD", "RUB"
    ) == Decimal("82.5")

    assert route.call_count == 2


@respx.mock
def test_retry_then_fail(monkeypatch):
    monkeypatch.setattr(
        RateClient._request.retry, "wait", wait_none()
    )

    route = respx.get(URL).mock(
        side_effect=httpx.ConnectError("Network error")
    )

    with pytest.raises(ExternalServiceError):
        RateClient().get_rate("USD", "RUB")

    assert route.call_count == 3


@respx.mock
def test_http_error():
    respx.get(URL).respond(404)

    with pytest.raises(ExternalServiceError):
        RateClient().get_rate("USD", "RUB")


@respx.mock
@pytest.mark.parametrize("rate", [0, -1, "invalid"])
def test_invalid_rate(rate):
    respx.get(URL).respond(200, json={
        "result": "success",
        "rates": {"RUB": rate}
    })

    with pytest.raises(ExternalServiceError):
        RateClient().get_rate("USD", "RUB")


@respx.mock
def test_missing_currency():
    respx.get(URL).respond(200, json={
        "result": "success",
        "rates": {}
    })

    with pytest.raises(ExternalServiceError):
        RateClient().get_rate("USD", "RUB")