# REPORT — Янжима

**Вариант:** А (пара А: Янжима + Лера)  **Ветка:** `part1-yanzhima`
**Выбранные измерения:** D2a (FastAPI `exception_handler`), D3a (unit-тесты на fake-repository)

## Что сделано

Полный вариант А: три сущности — **Sale**, **Product**, **KpiMetric**.

- **CRUD через REST:** `/sales`, `/products`, `/kpi`.
- **Repository + Unit of Work + сервисный слой:** `SqlRepository[T]`, `SaleRepository`, `ProductRepository`, `KpiRepository`,
  `UnitOfWork` (контекстный менеджер, commit/rollback, перевод `IntegrityError` в `ConflictError`), `SaleService`, `ProductService`, `KpiService`.
- **Трёхуровневая валидация:**
  1. Pydantic — формат (сумма > 0 с 2 знаками, валюта из 3 букв, период `YYYY-MM`, SKU по шаблону);
  2. домен — дата продажи не в будущем, допустимые переходы статуса (`new → completed → refunded`),
     KPI нельзя вносить за будущий период, товар с незавершёнными продажами нельзя деактивировать;
  3. `CheckConstraint` в БД — `amount > 0`, `quantity > 0`, допустимые статусы, `price > 0`, длина SKU, `plan > 0`, `fact >= 0`, `UNIQUE(manager, period)`, `UNIQUE(sku)`.
- **Иерархия исключений:** `AppError` → `ValidationError` / `BusinessRuleError` (422), `NotFoundError` (404), `ConflictError` (409).
- **Тесты:** 57 тестов сервисного слоя, схем, домена и exception_handler (`pytest -v` зелёный).

## Чем отличаюсь от Леры

Лера делает тот же вариант А с теми же тремя сущностями, но иначе:

| | Янжима | Лера |
|---|---|---|
| D2 | `exception_handler` | middleware |
| D3 | fake-repository unit | in-memory SQLite integration |

Дополнительно: у меня продажа ссылается на товар свободным полем `product_name`, а запрет деактивации товара с незавершёнными продажами
проверяется сервисом через два репозитория в одной транзакции. Тесты не трогают БД: `FakeRepo` / `FakeUoW` подменяют инфраструктуру,
проверяется только логика сервисов. Ограничения БД проверяются лишь на уровне декларации; реальную работу с БД покрывают интеграционные тесты Леры.
