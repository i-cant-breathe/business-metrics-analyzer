class KpiError(Exception):
    """Базовая ошибка бизнес-правил KPI (HTTP 422)."""


class InvalidPlanError(KpiError):
    """BR-06: план должен быть положительным."""


class InvalidSaleError(KpiError):
    """BR-08: сумма учитываемой продажи должна быть положительной."""


class MissingPlanError(KpiError):
    """Для менеджера из продаж не задан план."""


class UnknownCurrencyError(KpiError):
    """Для валюты нет курса."""


class RatesUnavailableError(Exception):
    """Сервис курсов недоступен после всех повторов (HTTP 503)."""
