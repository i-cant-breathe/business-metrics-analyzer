"""Иерархия исключений и их соответствие HTTP-кодам."""


class AppError(Exception):
    """Базовое исключение приложения."""

    http_status = 500
    code = "app_error"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class ValidationError(AppError):
    http_status = 422
    code = "validation_error"


class BusinessRuleError(AppError):
    http_status = 422
    code = "business_rule_violation"


class NotFoundError(AppError):
    http_status = 404
    code = "not_found"


class ConflictError(AppError):
    http_status = 409
    code = "conflict"
