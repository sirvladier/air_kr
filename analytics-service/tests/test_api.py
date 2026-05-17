from fastapi.testclient import TestClient

from app.main import app, get_repository


AUTH_HEADERS = {"X-API-Token": "dev-integration-token"}


class FakeRepository:
    def __init__(self, rows):
        self.rows = rows

    def fetch_chart_data(self, request):
        return self.rows


def override_repository(rows):
    app.dependency_overrides[get_repository] = lambda: FakeRepository(rows)


def clear_overrides():
    app.dependency_overrides.clear()


def test_chart_data_success():
    override_repository(
        [
            {"label": "2026-01", "value": 125000.0},
            {"label": "2026-02", "value": 158500.0},
        ]
    )
    client = TestClient(app)

    response = client.post(
        "/api/v1/sales-analytics/chart-data",
        headers=AUTH_HEADERS,
        json={
            "period_from": "2026-01-01",
            "period_to": "2026-02-28",
            "metric": "revenue",
            "group_by": "month",
            "category": "all",
            "chart_type": "bar",
        },
    )

    clear_overrides()
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["metric"]["code"] == "revenue"
    assert payload["metadata"]["points_count"] == 2
    assert payload["data"][0] == {"label": "2026-01", "value": 125000.0}


def test_chart_data_returns_404_for_empty_result():
    override_repository([])
    client = TestClient(app)

    response = client.post(
        "/api/v1/sales-analytics/chart-data",
        headers=AUTH_HEADERS,
        json={
            "period_from": "2025-01-01",
            "period_to": "2025-01-31",
            "metric": "orders_count",
            "group_by": "day",
            "category": "all",
            "chart_type": "line",
        },
    )

    clear_overrides()
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "no_data"


def test_chart_data_rejects_wrong_date_order():
    override_repository([{"label": "2026-01-01", "value": 1.0}])
    client = TestClient(app)

    response = client.post(
        "/api/v1/sales-analytics/chart-data",
        headers=AUTH_HEADERS,
        json={
            "period_from": "2026-02-01",
            "period_to": "2026-01-01",
            "metric": "orders_count",
            "group_by": "day",
            "category": "all",
            "chart_type": "line",
        },
    )

    clear_overrides()
    assert response.status_code == 422


def test_chart_data_rejects_unsupported_metric():
    override_repository([{"label": "2026-01-01", "value": 1.0}])
    client = TestClient(app)

    response = client.post(
        "/api/v1/sales-analytics/chart-data",
        headers=AUTH_HEADERS,
        json={
            "period_from": "2026-01-01",
            "period_to": "2026-01-31",
            "metric": "profit",
            "group_by": "day",
            "category": "all",
            "chart_type": "line",
        },
    )

    clear_overrides()
    assert response.status_code == 422


def test_chart_data_requires_api_token():
    override_repository([{"label": "2026-01-01", "value": 1.0}])
    client = TestClient(app)

    response = client.post(
        "/api/v1/sales-analytics/chart-data",
        json={
            "period_from": "2026-01-01",
            "period_to": "2026-01-31",
            "metric": "orders_count",
            "group_by": "day",
            "category": "all",
            "chart_type": "line",
        },
    )

    clear_overrides()
    assert response.status_code == 401
