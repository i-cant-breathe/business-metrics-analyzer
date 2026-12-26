from app.masha.celery_app import celery_app
from app.masha.services import BusinessService
from app.masha.exceptions import DomainError


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=10,
)
def recalculate_kpi(self, month: str) -> dict:
    try:
        service = BusinessService()
        metrics = service.calculate_for_month(month)

        return {
            name: str(value)
            for name, value in metrics.items()
        }

    except DomainError:
        raise

    except Exception as exc:
        raise self.retry(exc=exc)