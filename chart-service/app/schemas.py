from datetime import date
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class Metric(str, Enum):
    revenue = "revenue"
    orders_count = "orders_count"
    average_check = "average_check"
    cancelled_orders = "cancelled_orders"


class GroupBy(str, Enum):
    day = "day"
    week = "week"
    month = "month"
    category = "category"


class ChartType(str, Enum):
    line = "line"
    bar = "bar"
    pie = "pie"


class ChartRequest(BaseModel):
    period_from: date
    period_to: date
    metric: Metric
    group_by: GroupBy
    category: str = Field(default="all", min_length=1, max_length=64)
    chart_type: ChartType

    @field_validator("category")
    @classmethod
    def normalize_category(cls, value: str) -> str:
        return value.strip() or "all"

    @model_validator(mode="after")
    def validate_period(self) -> "ChartRequest":
        if self.period_from > self.period_to:
            raise ValueError("period_from must be earlier than or equal to period_to")
        return self


class ChartPoint(BaseModel):
    label: str
    value: float


class MetricInfo(BaseModel):
    code: Metric
    label: str
    unit: str


class ChartInfo(BaseModel):
    type: ChartType
    group_by: GroupBy


class AnalyticsResponse(BaseModel):
    status: Literal["success"] = "success"
    request: ChartRequest
    metric: MetricInfo
    chart: ChartInfo
    data: list[ChartPoint]
    metadata: dict[str, Any]


class ChartRenderResponse(BaseModel):
    status: Literal["success"] = "success"
    mime_type: Literal["image/png"] = "image/png"
    image_base64: str
    analytics: AnalyticsResponse
    renderer: dict[str, Any]


class ErrorResponse(BaseModel):
    status: Literal["error"] = "error"
    code: str
    message: str
