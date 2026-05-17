# Интеграционное решение для аналитики продаж

Runnable MVP по курсовой работе: веб-интерфейс отправляет параметры графика в `chart-service`, тот вызывает внутренний `analytics-service`, получает подготовленные данные продаж из PostgreSQL и возвращает PNG-график вместе со служебным JSON.

## Состав

- `analytics-service` - FastAPI-сервис поставщика данных: `POST /api/v1/sales-analytics/chart-data`.
- `chart-service` - FastAPI-сервис потребителя данных и генерации PNG: `POST /api/v1/charts/render`, `POST /api/v1/charts/render.png`.
- `frontend` - статический интерфейс выбора параметров и просмотра результата.
- `reverse-proxy` - Nginx, внешний вход в систему.
- `analytics-db` - PostgreSQL с тестовыми заказами интернет-магазина из `db/init.sql`.

## Запуск

```powershell
docker compose up --build
```

После запуска откройте:

```text
http://localhost:8080
```

Порт можно поменять через `.env` или переменную `APP_PORT`.

## Пример запроса

```powershell
curl -X POST http://localhost:8080/api/v1/charts/render `
  -H "Content-Type: application/json" `
  -d "{\"period_from\":\"2026-01-01\",\"period_to\":\"2026-03-31\",\"metric\":\"revenue\",\"group_by\":\"month\",\"category\":\"all\",\"chart_type\":\"bar\"}"
```

Для прямого PNG:

```powershell
curl -X POST http://localhost:8080/api/v1/charts/render.png `
  -H "Content-Type: application/json" `
  -o chart.png `
  -d "{\"period_from\":\"2026-01-01\",\"period_to\":\"2026-03-31\",\"metric\":\"orders_count\",\"group_by\":\"week\",\"category\":\"all\",\"chart_type\":\"line\"}"
```

## Контракт запроса

```json
{
  "period_from": "2026-01-01",
  "period_to": "2026-03-31",
  "metric": "revenue",
  "group_by": "month",
  "category": "all",
  "chart_type": "bar"
}
```

Допустимые значения:

- `metric`: `revenue`, `orders_count`, `average_check`, `cancelled_orders`
- `group_by`: `day`, `week`, `month`, `category`
- `category`: `all`, `electronics`, `books`, `home`, `sports`, `beauty`
- `chart_type`: `line`, `bar`, `pie`

## Проверка

Тесты не требуют реальной БД, потому что внешние зависимости подменяются:

```powershell
docker compose run --rm --no-deps analytics-service pytest
docker compose run --rm --no-deps chart-service pytest
```

Smoke-проверка после запуска:

```powershell
curl http://localhost:8080/health
curl http://localhost:8080/api/v1/charts/status
```

## Безопасность

`analytics-service` не публикуется наружу через Nginx. Внутренний запрос `chart-service -> analytics-service` подписывается заголовком `X-API-Token`; значение задается переменной `SERVICE_API_TOKEN`.
