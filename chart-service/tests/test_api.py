import base64

from fastapi.testclient import TestClient

from app.analytics_client import UpstreamContractError, UpstreamServiceError
from app.main import app, get_analytics_client
from app.schemas import AnalyticsResponse


SAMPLE_ANALYTICS = {
    "status": "success",
    "request": {
        "period_from": "2026-01-01",
        "period_to": "2026-03-31",
        "metric": "revenue",
        "group_by": "month",
        "category": "all",
        "chart_type": "bar",
    },
    "metric": {"code": "revenue", "label": "Выручка", "unit": "RUB"},
    "chart": {"type": "bar", "group_by": "month"},
    "data": [
        {"label": "2026-01", "value": 216710.0},
        {"label": "2026-02", "value": 213000.0},
        {"label": "2026-03", "value": 271160.0},
    ],
    "metadata": {
        "points_count": 3,
        "generated_by": "analytics-service",
        "contract_version": "1.0",
    },
}


class FakeAnalyticsClient:
    def __init__(self, result=None, error=None):
        self.result = result or AnalyticsResponse.model_validate(SAMPLE_ANALYTICS)
        self.error = error

    async def fetch_chart_data(self, request):
        if self.error:
            raise self.error
        return self.result


def override_client(fake_client):
    app.dependency_overrides[get_analytics_client] = lambda: fake_client


def clear_overrides():
    app.dependency_overrides.clear()


def request_payload(chart_type="bar"):
    return {
        "period_from": "2026-01-01",
        "period_to": "2026-03-31",
        "metric": "revenue",
        "group_by": "month",
        "category": "all",
        "chart_type": chart_type,
    }


def test_render_json_returns_png_base64_and_metadata():
    override_client(FakeAnalyticsClient())
    client = TestClient(app)

    response = client.post("/api/v1/charts/render", json=request_payload())

    clear_overrides()
    assert response.status_code == 200
    payload = response.json()
    image = base64.b64decode(payload["image_base64"])
    assert image.startswith(b"\x89PNG")
    assert payload["analytics"]["metric"]["code"] == "revenue"
    assert payload["renderer"]["format"] == "png"


def test_render_png_returns_image_response():
    override_client(FakeAnalyticsClient())
    client = TestClient(app)

    response = client.post("/api/v1/charts/render.png", json=request_payload())

    clear_overrides()
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")


def test_render_maps_analytics_timeout_to_503():
    override_client(
        FakeAnalyticsClient(
            error=UpstreamServiceError(
                status_code=503,
                code="analytics_unavailable",
                message="Сервис аналитики временно недоступен",
            )
        )
    )
    client = TestClient(app)

    response = client.post("/api/v1/charts/render", json=request_payload())

    clear_overrides()
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "analytics_unavailable"


def test_render_maps_no_data_to_404():
    override_client(
        FakeAnalyticsClient(
            error=UpstreamServiceError(
                status_code=404,
                code="no_data",
                message="Данные по заданным параметрам отсутствуют",
            )
        )
    )
    client = TestClient(app)

    response = client.post("/api/v1/charts/render", json=request_payload())

    clear_overrides()
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "no_data"


def test_render_maps_invalid_contract_to_502():
    override_client(FakeAnalyticsClient(error=UpstreamContractError()))
    client = TestClient(app)

    response = client.post("/api/v1/charts/render", json=request_payload())

    clear_overrides()
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "invalid_analytics_contract"


def test_render_rejects_unsupported_chart_type():
    override_client(FakeAnalyticsClient())
    client = TestClient(app)

    response = client.post("/api/v1/charts/render", json=request_payload("scatter"))

    clear_overrides()
    assert response.status_code == 422
