from decimal import Decimal

from sqlalchemy import select, func
from sqlalchemy.dialects.sqlite import insert

from app.masha.models import Manager, Sale, KpiMetric


class Repository:
    def __init__(self, session):
        self.session = session

    def get_manager(self, manager_id):
        return self.session.get(Manager, manager_id)

    def manager_has_sales(self, manager_id):
        stmt = select(Sale.id).where(
            Sale.manager_id == manager_id
        ).limit(1)

        return self.session.scalar(stmt) is not None

    def delete_manager(self, manager):
        self.session.delete(manager)

    def upsert_sale(self, data):
        stmt = insert(Sale).values(**data)

        stmt = stmt.on_conflict_do_update(
            index_elements=["source_id"],
            set_={
                key: stmt.excluded[key]
                for key in data
                if key != "source_id"
            },
        )

        self.session.execute(stmt)

    def totals(self, start, end):
        stmt = select(
            func.sum(Sale.revenue),
            func.sum(Sale.cost),
            func.sum(Sale.orders_count),
        ).where(
            Sale.sale_date >= start,
            Sale.sale_date < end,
        )

        revenue, cost, orders = (
            self.session.execute(stmt).one()
        )

        return (
            Decimal(revenue or 0),
            Decimal(cost or 0),
            int(orders or 0),
        )

    def upsert_metric(self, period, name, value):
        stmt = insert(KpiMetric).values(
            period=period,
            metric_name=name,
            value=value,
        )

        stmt = stmt.on_conflict_do_update(
            index_elements=["period", "metric_name"],
            set_={"value": stmt.excluded.value},
        )

        self.session.execute(stmt)