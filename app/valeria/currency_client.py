"""D4b (Валерия): асинхронный клиент — httpx.AsyncClient + asyncio.gather + tenacity (async)."""
import asyncio
import logging
import os
from decimal import Decimal

import httpx
from tenacity import (
    AsyncRetrying, before_sleep_log, retry_if_exception_type, stop_after_attempt,
    wait_exponential,
)

from app.valeria.exceptions import RatesUnavailableError

log = logging.getLogger(__name__)

DEFAULT_BASE_URL = os.getenv("RATES_API_URL", "https://open.er-api.com/v6")
BASE_CURRENCY = "RUB"


class _Retryable(Exception):
    """Временная ошибка (сеть, 5xx, 429)."""


class AsyncCurrencyClient:
    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 5.0,
        attempts: int = 3,
        wait_multiplier: float = 0.5,
        client: httpx.AsyncClient | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.attempts = attempts
        self.wait_multiplier = wait_multiplier
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def __aenter__(self) -> "AsyncCurrencyClient":
        return self

    async def __aexit__(self, *exc) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _fetch(self, currency: str) -> dict:
        try:
            resp = await self._client.get(f"{self.base_url}/latest/{currency}")
        except httpx.TransportError as e:
            raise _Retryable(str(e)) from e
        if resp.status_code == 429 or resp.status_code >= 500:
            raise _Retryable(f"HTTP {resp.status_code}")
        if resp.status_code != 200:
            raise RatesUnavailableError(
                f"Курс {currency}: сервис вернул HTTP {resp.status_code}"
            )
        try:
            data = resp.json()
        except ValueError as e:
            raise RatesUnavailableError(f"Курс {currency}: некорректный JSON") from e
        if data.get("result") != "success" or "rates" not in data:
            raise RatesUnavailableError(f"Курс {currency}: неожиданный формат ответа")
        return data

    async def get_rate(self, currency: str, base: str = BASE_CURRENCY) -> Decimal:
        """Сколько `base` стоит 1 единица `currency` (запрос /latest/{currency})."""
        if currency == base:
            return Decimal("1")
        retryer = AsyncRetrying(
            stop=stop_after_attempt(self.attempts),
            wait=wait_exponential(multiplier=self.wait_multiplier, max=10),
            retry=retry_if_exception_type(_Retryable),
            before_sleep=before_sleep_log(log, logging.WARNING),
            reraise=True,
        )
        try:
            data = await retryer(self._fetch, currency)
        except _Retryable as e:
            raise RatesUnavailableError(
                f"Курс {currency} недоступен после {self.attempts} попыток: {e}"
            ) from e
        value = data["rates"].get(base)
        if value is None or Decimal(str(value)) <= 0:
            raise RatesUnavailableError(f"В ответе нет курса {currency}->{base}")
        return Decimal(str(value))

    async def get_rates(self, currencies: set[str]) -> dict[str, Decimal]:
        """Все курсы запрашиваются параллельно (asyncio.gather)."""
        ordered = sorted(currencies)
        values = await asyncio.gather(*(self.get_rate(c) for c in ordered))
        return dict(zip(ordered, values))
