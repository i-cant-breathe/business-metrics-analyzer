from app.valeria.currency_client import AsyncCurrencyClient
from app.valeria.kpi import build_report, foreign_currencies, report_to_dict
from app.valeria.schemas import KpiRequest


async def calculate(request: KpiRequest, client: AsyncCurrencyClient) -> list[dict]:
    records = [s.to_record() for s in request.sales]
    needed = foreign_currencies(records)
    rates = await client.get_rates(needed) if needed else {}
    return report_to_dict(build_report(records, request.plans, rates))
