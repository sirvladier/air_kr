import base64
import logging
import os
import time
import uuid
from collections.abc import Callable

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status

from .analytics_client import (
    AnalyticsClient,
    UpstreamContractError,
    UpstreamServiceError,
)
from .chart_renderer import ChartRenderError, render_png
from .schemas import ChartRenderResponse, ChartRequest, ErrorResponse

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("chart-service")

app = FastAPI(
    title="Chart Rendering Service",
    version="1.0.0",
    description="Requests sales analytics data and renders chart images.",
)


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


def get_analytics_client() -> AnalyticsClient:
    return AnalyticsClient.from_env()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "chart-service"}


@app.get("/api/v1/charts/status")
def chart_status() -> dict[str, list[str] | str]:
    return {
        "status": "ok",
        "service": "chart-service",
        "metrics": ["revenue", "orders_count", "average_check", "cancelled_orders"],
        "group_by": ["day", "week", "month", "category"],
        "chart_types": ["line", "bar", "pie"],
    }


@app.post(
    "/api/v1/charts/render",
    response_model=ChartRenderResponse,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def render_chart_json(
    request: ChartRequest,
    analytics_client: AnalyticsClient = Depends(get_analytics_client),
) -> ChartRenderResponse:
    analytics, image = await _build_chart(request, analytics_client)
    return ChartRenderResponse(
        image_base64=base64.b64encode(image).decode("ascii"),
        analytics=analytics,
        renderer={
            "generated_by": "chart-service",
            "format": "png",
            "bytes": len(image),
        },
    )


@app.post(
    "/api/v1/charts/render.png",
    responses={
        200: {"content": {"image/png": {}}},
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def render_chart_png(
    request: ChartRequest,
    analytics_client: AnalyticsClient = Depends(get_analytics_client),
) -> Response:
    _analytics, image = await _build_chart(request, analytics_client)
    return Response(
        content=image,
        media_type="image/png",
        headers={"Cache-Control": "no-store"},
    )


async def _build_chart(
    request: ChartRequest,
    analytics_client: AnalyticsClient,
):
    try:
        analytics = await analytics_client.fetch_chart_data(request)
        image = render_png(analytics)
        return analytics, image
    except UpstreamContractError as exc:
        raise _http_error(exc) from exc
    except UpstreamServiceError as exc:
        raise _http_error(exc) from exc
    except ChartRenderError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                code="unsupported_chart_type",
                message=str(exc),
            ).model_dump(),
        ) from exc


def _http_error(exc: UpstreamServiceError) -> HTTPException:
    return HTTPException(
        status_code=exc.status_code,
        detail=ErrorResponse(code=exc.code, message=exc.message).model_dump(),
    )
