from collections.abc import Callable
from typing import Any

from psycopg import Connection

from .database import get_connection
from .schemas import ChartDataRequest


MetricRow = dict[str, Any]
ConnectionFactory = Callable[[], Any]


GROUP_EXPRESSIONS = {
    "day": {
        "key": "o.order_date::date",
        "label": "to_char(o.order_date::date, 'YYYY-MM-DD')",
    },
    "week": {
        "key": "date_trunc('week', o.order_date)::date",
        "label": "to_char(date_trunc('week', o.order_date)::date, 'IYYY-\"W\"IW')",
    },
    "month": {
        "key": "date_trunc('month', o.order_date)::date",
        "label": "to_char(date_trunc('month', o.order_date)::date, 'YYYY-MM')",
    },
    "category": {
        "key": "c.name",
        "label": "c.name",
    },
}

METRIC_EXPRESSIONS = {
    "revenue": (
        "COALESCE(SUM(CASE WHEN o.status = 'completed' "
        "THEN o.total_amount ELSE 0 END), 0)::float"
    ),
    "orders_count": "COUNT(*)::float",
    "average_check": (
        "COALESCE(AVG(CASE WHEN o.status = 'completed' "
        "THEN o.total_amount END), 0)::float"
    ),
    "cancelled_orders": (
        "COUNT(*) FILTER (WHERE o.status = 'cancelled')::float"
    ),
}


class AnalyticsRepository:
    def __init__(self, connection_factory: ConnectionFactory = get_connection) -> None:
        self._connection_factory = connection_factory

    def fetch_chart_data(self, request: ChartDataRequest) -> list[MetricRow]:
        group = GROUP_EXPRESSIONS[request.group_by.value]
        metric_expression = METRIC_EXPRESSIONS[request.metric.value]

        query = f"""
            SELECT
                {group["label"]} AS label,
                {metric_expression} AS value,
                {group["key"]} AS sort_key
            FROM orders o
            JOIN categories c ON c.id = o.category_id
            WHERE o.order_date BETWEEN %(period_from)s AND %(period_to)s
              AND (%(category)s = 'all' OR c.id = %(category)s)
            GROUP BY sort_key, label
            ORDER BY sort_key;
        """

        params = {
            "period_from": request.period_from,
            "period_to": request.period_to,
            "category": request.category,
        }

        with self._connection_factory() as connection:
            typed_connection: Connection = connection
            with typed_connection.cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()

        return [{"label": row["label"], "value": float(row["value"])} for row in rows]
