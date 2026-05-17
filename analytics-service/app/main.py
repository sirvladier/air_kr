import logging
import os
import time
import uuid
from collections.abc import Callable

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from .database import get_connection
from .repository import AnalyticsRepository
from .schemas import (
    AnalyticsResponse,
    ChartDataRequest,
    ChartInfo,
    ErrorResponse,
    Metric,
    MetricInfo,
)

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("analytics-service")

app = FastAPI(
    title="Sales Analytics Service",
    version="1.0.0",
    description="Prepares e-commerce sales analytics data for chart rendering.",
)

METRIC_INFO = {
    Metric.revenue: MetricInfo(code=Metric.revenue, label="Выручка", unit="RUB"),
    Metric.orders_count: MetricInfo(
        code=Metric.orders_count,
        label="Количество заказов",
        unit="orders",
    ),
    Metric.average_check: MetricInfo(
        code=Metric.average_check,
        label="Средний чек",
        unit="RUB",
    ),
    Metric.cancelled_orders: MetricInfo(
        code=Metric.cancelled_orders,
        label="Отмененные заказы",
        unit="orders",
    ),
}


@app.middleware("http")
async def add_request_logging(request: Request, call_next: Callable):
    request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    response.headers["x-request-id"] = request_id
    logger.info(
        "request_id=%s method=%s path=%s status=%s elapsed_ms=%.2f",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    return response


def get_expected_token() -> str:
    return os.getenv("SERVICE_API_TOKEN", "dev-integration-token")


def require_api_token(x_api_token: str | None = Header(default=None)) -> None:
    if x_api_token != get_expected_token():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ErrorResponse(
                code="unauthorized",
                message="Недостаточно прав для обращения к сервису аналитики",
            ).model_dump(),
        )


def get_repository() -> AnalyticsRepository:
    return AnalyticsRepository(get_connection)


@app.exception_handler(ValidationError)
async def validation_exception_handler(
    _request: Request,
    exc: ValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ErrorResponse(
            code="validation_error",
            message=str(exc),
        ).model_dump(),
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "analytics-service"}


@app.post(
    "/api/v1/sales-analytics/chart-data",
    response_model=AnalyticsResponse,
    responses={
        401: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def get_chart_data(
    request: ChartDataRequest,
    _authorized: None = Depends(require_api_token),
    repository: AnalyticsRepository = Depends(get_repository),
) -> AnalyticsResponse:
    try:
        rows = repository.fetch_chart_data(request)
    except Exception as exc:
        logger.exception("analytics_query_failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(
                code="internal_error",
                message="Внутренняя ошибка сервиса аналитики",
            ).model_dump(),
        ) from exc

    if not rows:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                code="no_data",
                message="Данные по заданным параметрам отсутствуют",
            ).model_dump(),
        )

    return AnalyticsResponse(
        request=request,
        metric=METRIC_INFO[request.metric],
        chart=ChartInfo(type=request.chart_type, group_by=request.group_by),
        data=rows,
        metadata={
            "points_count": len(rows),
            "generated_by": "analytics-service",
            "contract_version": "1.0",
        },
    )
