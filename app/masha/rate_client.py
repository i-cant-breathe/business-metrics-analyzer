from decimal import Decimal, InvalidOperation

import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from app.masha.exceptions import ExternalServiceError


class RateClient:
    BASE_URL = "https://open.er-api.com/v6/latest"

    def __init__(self, timeout: float = 5.0):
        self.timeout = timeout

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, max=4),
        retry=retry_if_exception_type(httpx.TransportError),
        reraise=True,
    )
    def _request(self, client, currency):
        response = client.get(f"{self.BASE_URL}/{currency}")
        response.raise_for_status()
        return response.json()

    def get_rate(self, from_currency: str,
                 to_currency: str) -> Decimal:
        try:
            with httpx.Client(timeout=self.timeout) as client:
                data = self._request(
                    client, from_currency.upper()
                )

            if data["result"] != "success":
                raise ExternalServiceError("Ошибка API")

            rate = Decimal(
                str(data["rates"][to_currency.upper()])
            )

            if not rate.is_finite() or rate <= 0:
                raise ExternalServiceError("Некорректный курс")

            return rate

        except (httpx.HTTPError, KeyError, ValueError,
                TypeError, InvalidOperation) as exc:
            raise ExternalServiceError(
                f"Ошибка получения курса: {exc}"
            ) from exc