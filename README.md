# Business Metrics Analyzer

Учебный проект по дисциплине «Проектирование и разработка бизнес-ориентированного программного обеспечения».

## Бизнес-задача
Расчёт и визуализация ключевых показателей эффективности (KPI) предприятия.

## Используемые технологии
- Python 3.10+
- pandas
- matplotlib

## Инструкция по запуску
​```bash
python -m venv .venv
source .venv/bin/activate  # или .venv\Scripts\activate для Windows
pip install -r requirements.txt
python main.py
​```

Практическое занятие №6 «Разработка бизнес-логики» по дисциплине «Проектирование и разработка бизнес-ориентированного ПО».
Сервис анализа бизнес-метрик: продажи, товары, KPI менеджеров и пересчёт выручки по курсам валют.

> Код предыдущих практических занятий (`src/`, `migrations/`, `main.py` и др.) не изменялся.
> Всё, что относится к ПЗ-6, лежит в пакете `app/` и в `tests/<имя>/`.

## Команда и варианты

Выбраны два варианта — **А** и **Б**. Каждая пара делает свой вариант, и **обе участницы пары делают его целиком**,
отличаясь по измерениям D1–D5: получается по два независимых решения каждого варианта.

| Пара | Участницы | Вариант | Ветки |
|------|-----------|---------|-------|
| А | Янжима, Лера | А — CRUD (Sale, Product, KpiMetric), Repository + UoW, валидация, исключения | `part1-yanzhima`, `part1-lera` |
| Б | Маша, Валерия | Б — внешний API, KPI-правила BR-05…08, async, фоновые задачи | `part2-masha`, `part2-valeria` |

Различия внутри пар (D2/D3 и D4/D5): [`docs/DIVISION.md`](../../../Downloads/files/business-metrics-analyzer-pz6/docs/DIVISION.md).
Архитектура и бизнес-правила: [`docs/ARCHITECTURE.md`](../../../Downloads/files/business-metrics-analyzer-pz6/docs/ARCHITECTURE.md).
Отчёты участниц: [`docs/reports/`](docs/reports/).

## Структура

```
app/
  core/        общая фабрика сессий SQLAlchemy
  yanzhima/    Sale + Product + KpiMetric   (exception_handler, fake-тесты)
  lera/        Sale + Product + KpiMetric   (middleware, SQLite-интеграция)
  masha/       KPI-расчёт, sync httpx + tenacity, Celery + Redis
  valeria/     KPI-расчёт, async httpx + gather, BackgroundTasks
tests/         тесты по пакетам: tests/<имя>/
docs/          DIVISION.md, ARCHITECTURE.md, reports/
```

Каждый пакет самодостаточен и запускается отдельным приложением.

## Запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

pytest -v                         # все тесты
pytest -v tests/yanzhima              # тесты одной участницы

uvicorn app.yanzhima.api:app --reload       # Sale, Product, KPI-метрики (Янжима)
uvicorn app.lera.api:app --reload   # Sale, Product, KPI-метрики (Лера)
uvicorn app.masha.api:app --reload      # KPI-расчёт (sync, Celery)
uvicorn app.valeria.api:app --reload    # KPI-расчёт (async, BackgroundTasks)
```

Для боевого режима Маши нужен Redis и воркер:

```bash
export CELERY_BROKER_URL=redis://localhost:6379/0
celery -A app.masha.tasks.celery_app worker --loglevel=info
```

Для тестов Redis и интернет **не нужны**: HTTP-вызовы мокаются через `respx`, Celery работает в eager-режиме.

## Git-процесс

Ветки: `main`, `part1-yanzhima`, `part1-lera`, `part2-masha`, `part2-valeria`.
Прямые коммиты в `main` запрещены, слияние — только через Pull Request с ревью напарницы по варианту.


## Автор
Студент группы Б1123-38.03.05ба(1), Шагжина Янжима, Габагуева Валерия, Ильина Валерия, Григор Мария.

