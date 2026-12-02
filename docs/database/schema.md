# Схема базы данных Business Metrics Analyzer

## 1. ER-диаграмма

![ER-диаграмма](./er_diagram.png)

База данных включает 6 таблиц, 35 атрибутов и 4 связи типа «один ко многим». Структура соответствует третьей нормальной форме (3НФ) в рамках принятых бизнес-правил.

## 2. Таблицы

### users (User)

Хранение учётных записей пользователей системы.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK | Идентификатор пользователя |
| username | VARCHAR(32) | UNIQUE, NOT NULL | Логин |
| email | VARCHAR(80) | UNIQUE, NOT NULL | Электронная почта |
| password_hash | VARCHAR(255) | NOT NULL | Хэш пароля |
| role | VARCHAR(12) | NOT NULL | Роль пользователя |
| department | VARCHAR(60) | NULL | Подразделение |
| created_at | TIMESTAMP | NOT NULL | Дата и время регистрации |

Допустимые роли: director, manager, analyst, admin.

### products (Product)

Хранение информации о товарах.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK | Идентификатор товара |
| name | VARCHAR(80) | NOT NULL | Наименование товара |
| category | VARCHAR(40) | NOT NULL | Категория товара |
| price | NUMERIC(9,2) | NOT NULL, >= 0 | Цена единицы товара |

### sales (Sale)

Хранение исходных данных о продажах для расчёта KPI.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK | Идентификатор записи |
| sale_date | DATE | NOT NULL | Дата продажи |
| revenue | NUMERIC(10,2) | NOT NULL, >= 0 | Выручка |
| cost | NUMERIC(10,2) | NOT NULL, >= 0 | Себестоимость |
| orders_count | INTEGER | NOT NULL, >= 0 | Количество заказов |
| visits_count | INTEGER | NULL, >= 0 | Количество посещений |
| product_id | INTEGER | FK, NOT NULL | Идентификатор товара |
| manager_id | INTEGER | FK, NOT NULL | Идентификатор менеджера |

Поле manager_id ссылается на пользователя с ролью manager. При отсутствии данных о посещениях конверсия не рассчитывается.

### kpi (Kpi)

Хранение рассчитанных месячных показателей эффективности компании.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK | Идентификатор показателя |
| period | DATE | NOT NULL | Первый день месяца расчёта |
| value | NUMERIC(18,4) | NOT NULL | Значение KPI |
| calculated_at | TIMESTAMP | NOT NULL | Дата и время расчёта |
| metric_id | INTEGER | FK, NOT NULL | Идентификатор метрики |

Для сочетания period и metric_id устанавливается составное ограничение UNIQUE.

Показатели отдельных менеджеров, подразделений и произвольных периодов рассчитываются по исходным данным таблицы sales.

### reports (Report)

Хранение информации о сформированных отчётах.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK | Идентификатор отчёта |
| report_type | VARCHAR(10) | NOT NULL | Вид отчёта |
| period_start | DATE | NOT NULL | Начало отчётного периода |
| period_end | DATE | NOT NULL | Конец отчётного периода |
| file_path | VARCHAR(255) | NULL | Путь к файлу отчёта |
| created_at | TIMESTAMP | NOT NULL | Дата и время формирования |
| created_by | INTEGER | FK, NOT NULL | Идентификатор автора |

Дата окончания периода должна быть не раньше даты начала.

### metric_settings (MetricSetting)

Хранение настроек рассчитываемых показателей.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK | Идентификатор метрики |
| metric_name | VARCHAR(32) | UNIQUE, NOT NULL | Уникальный код метрики |
| formula | TEXT | NOT NULL | Описание формулы расчёта |
| is_active | BOOLEAN | NOT NULL | Признак активности метрики |

Основные показатели: выручка, средний чек, конверсия и рентабельность.

## 3. Связи

| Родительская таблица | Дочерняя таблица | Тип | Ключ |
|---|---|---|---|
| users | sales | 1:N | sales.manager_id → users.id |
| products | sales | 1:N | sales.product_id → products.id |
| users | reports | 1:N | reports.created_by → users.id |
| metric_settings | kpi | 1:N | kpi.metric_id → metric_settings.id |

Каждая дочерняя запись связана с одной родительской записью. Родительская запись может иметь от нуля до нескольких дочерних записей.
