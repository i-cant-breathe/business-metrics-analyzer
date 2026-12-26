class DomainError(Exception):
    pass

class ExternalServiceError(DomainError):
    pass

class ValidationError(DomainError):
    pass

class NotFoundError(DomainError):
    pass

class ConflictError(DomainError):
    pass