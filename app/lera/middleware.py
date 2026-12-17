"""D2b (Лера): обработка исключений через middleware-обёртку."""
import logging

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.lera.exceptions import AppError

log = logging.getLogger(__name__)


class ErrorMappingMiddleware(BaseHTTPMiddleware):
    """Перехватывает AppError любого эндпоинта и превращает в JSON с HTTP-кодом.

    Неожиданные исключения превращаются в 500 без утечки деталей.
    """

    async def dispatch(self, request, call_next):
        try:
            return await call_next(request)
        except AppError as exc:
            return JSONResponse(
                status_code=exc.http_status,
                content={"error": exc.code, "detail": exc.message},
            )
        except Exception:  # noqa: BLE001
            log.exception("Необработанная ошибка")
            return JSONResponse(
                status_code=500,
                content={"error": "internal_error", "detail": "Внутренняя ошибка сервера"},
            )
