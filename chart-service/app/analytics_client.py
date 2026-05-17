import os
import uuid

import httpx
from pydantic import ValidationError

from .schemas import AnalyticsResponse, ChartRequest


class UpstreamServiceError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


class UpstreamContractError(UpstreamServiceError):
    def __init__(self) -> None:
        super().__init__(
            status_code=502,
            code="invalid_analytics_contract",
            message="Получены некорректные данные для построения графика",
        )


class AnalyticsClient:
    def __init__(
        self,
        base_url: str,
        api_token: str,
        timeout_seconds: float = 3.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_token = api_token
        self.timeout_seconds = timeout_seconds

    @classmethod
    def from_env(cls) -> "AnalyticsClient":
        return cls(
            base_url=os.getenv("ANALYTICS_SERVICE_URL", "http://localhost:8001"),
            api_token=os.getenv("SERVICE_API_TOKEN", "dev-integration-token"),
            timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "3")),
        )

    async def fetch_chart_data(self, request: ChartRequest) -> AnalyticsResponse:
        url = f"{self.base_url}/api/v1/sales-analytics/chart-data"
        headers = {
            "X-API-Token": self.api_token,
            "X-Request-ID": str(uuid.uuid4()),
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(
                    url,
                    headers=headers,
                    json=request.model_dump(mode="json"),
                )
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            raise UpstreamServiceError(
                status_code=503,
                code="analytics_unavailable",
                message="Сервис аналитики временно недоступен",
            ) from exc

        if response.status_code == 404:
            raise UpstreamServiceError(
                status_code=404,
                code="no_data",
                message="Данные по заданным параметрам отсутствуют",
            )

        if response.status_code in (400, 422):
            raise UpstreamServiceError(
                status_code=400,
                code="invalid_chart_parameters",
                message="Некорректные параметры построения графика",
            )

        if response.status_code in (401, 403, 503) or response.status_code >= 500:
            raise UpstreamServiceError(
                status_code=503,
                code="analytics_unavailable",
                message="Сервис аналитики временно недоступен",
            )

        if response.status_code != 200:
            raise UpstreamServiceError(
                status_code=502,
                code="analytics_error",
                message="Сервис аналитики вернул ошибку",
            )

        try:
            return AnalyticsResponse.model_validate(response.json())
        except (ValueError, ValidationError) as exc:
            raise UpstreamContractError() from exc
