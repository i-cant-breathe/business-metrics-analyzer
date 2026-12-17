"""D3 (Янжима): fake-репозитории и fake Unit of Work — без БД."""
from sqlalchemy.exc import IntegrityError



class FakeRepo:
    def __init__(self):
        self.items: dict[int, object] = {}
        self._next = 1
        self.fail_with: Exception | None = None

    def add(self, entity):
        if self.fail_with:
            raise self.fail_with
        entity.id = self._next
        self.items[self._next] = entity
        self._next += 1
        return entity

    def get(self, entity_id):
        return self.items.get(entity_id)

    def list(self):
        return list(self.items.values())

    def delete(self, entity):
        self.items.pop(entity.id)


class FakeSaleRepo(FakeRepo):
    def count_open_by_product(self, product_name):
        return sum(
            1 for s in self.items.values()
            if s.product_name == product_name and s.status == "new"
        )


class FakeProductRepo(FakeRepo):
    def get_by_sku(self, sku):
        return next((p for p in self.items.values() if p.sku == sku), None)


class FakeKpiRepo(FakeRepo):
    def get_by_manager_period(self, manager_name, period):
        for k in self.items.values():
            if k.manager_name == manager_name and k.period == period:
                return k
        return None


class FakeUoW:
    """Общие репозитории живут между вызовами фабрики — как «база» в памяти."""

    def __init__(self, sales: FakeSaleRepo, kpis: FakeKpiRepo, products: FakeProductRepo):
        self.sales, self.kpis, self.products = sales, kpis, products
        self.committed = 0

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def commit(self):
        self.committed += 1


def make_uow_factory():
    sales, kpis, products = FakeSaleRepo(), FakeKpiRepo(), FakeProductRepo()
    uows: list[FakeUoW] = []

    def factory():
        uow = FakeUoW(sales, kpis, products)
        uows.append(uow)
        return uow

    factory.sales, factory.kpis, factory.products, factory.uows = sales, kpis, products, uows
    return factory


def integrity_error() -> IntegrityError:
    return IntegrityError("INSERT", {}, Exception("CHECK constraint failed"))
