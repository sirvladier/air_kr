import math
import os
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .schemas import AnalyticsResponse, ChartType


class ChartRenderError(Exception):
    pass


WIDTH = 1400
HEIGHT = 800
BG = "#ffffff"
TEXT = "#17202a"
MUTED = "#5f6b7a"
GRID = "#e5e7eb"
AXIS = "#9ca3af"
ACCENT = "#0f766e"
ACCENT_DARK = "#0b4f4a"
AMBER = "#f59e0b"
PALETTE = [ACCENT, AMBER, "#6366f1", "#ef4444", "#14b8a6", "#8b5cf6", "#84cc16"]


def render_png(analytics: AnalyticsResponse) -> bytes:
    labels = [point.label for point in analytics.data]
    values = [point.value for point in analytics.data]
    chart_type = analytics.chart.type

    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)
    fonts = {
        "title": _font(34, bold=True),
        "subtitle": _font(22),
        "label": _font(20),
        "small": _font(17),
    }

    title = f"{analytics.metric.label}: {analytics.request.period_from} - {analytics.request.period_to}"
    draw.text((60, 42), title, fill=TEXT, font=fonts["title"])
    draw.text(
        (60, 92),
        f"Группировка: {analytics.chart.group_by.value}; единица: {analytics.metric.unit}",
        fill=MUTED,
        font=fonts["subtitle"],
    )

    if chart_type == ChartType.line:
        _render_xy_chart(draw, labels, values, fonts, analytics.metric.unit, mode="line")
    elif chart_type == ChartType.bar:
        _render_xy_chart(draw, labels, values, fonts, analytics.metric.unit, mode="bar")
    elif chart_type == ChartType.pie:
        _render_pie(draw, labels, values, fonts)
    else:
        raise ChartRenderError("Выбранный тип графика не поддерживается")

    output = BytesIO()
    image.save(output, format="PNG")
    output.seek(0)
    return output.read()


def _render_xy_chart(
    draw: ImageDraw.ImageDraw,
    labels: list[str],
    values: list[float],
    fonts: dict[str, ImageFont.ImageFont],
    unit: str,
    mode: str,
) -> None:
    left, top, right, bottom = 120, 160, 1320, 650
    chart_width = right - left
    chart_height = bottom - top
    max_value = max(values) if values else 0
    axis_max = _nice_axis_max(max_value)

    draw.line((left, top, left, bottom), fill=AXIS, width=2)
    draw.line((left, bottom, right, bottom), fill=AXIS, width=2)

    for index in range(6):
        ratio = index / 5
        y = bottom - ratio * chart_height
        tick_value = axis_max * ratio
        draw.line((left, y, right, y), fill=GRID, width=1)
        draw.text(
            (42, y - 12),
            _format_number(tick_value),
            fill=MUTED,
            font=fonts["small"],
        )

    if not values:
        _draw_empty(draw, fonts)
        return

    if mode == "bar":
        slot = chart_width / max(len(values), 1)
        bar_width = max(8, min(56, slot * 0.58))
        for index, value in enumerate(values):
            x_center = left + slot * index + slot / 2
            x0 = x_center - bar_width / 2
            x1 = x_center + bar_width / 2
            y = bottom - (value / axis_max) * chart_height if axis_max else bottom
            draw.rounded_rectangle((x0, y, x1, bottom), radius=5, fill=ACCENT)
    elif mode == "line":
        points = []
        for index, value in enumerate(values):
            x = left + (chart_width * index / max(len(values) - 1, 1))
            y = bottom - (value / axis_max) * chart_height if axis_max else bottom
            points.append((x, y))

        if len(points) == 1:
            x, y = points[0]
            draw.ellipse((x - 7, y - 7, x + 7, y + 7), fill=ACCENT_DARK)
        else:
            draw.line(points, fill=ACCENT, width=5, joint="curve")
            for x, y in points:
                draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=ACCENT_DARK)

    label_step = max(1, math.ceil(len(labels) / 10))
    for index, label in enumerate(labels):
        if index % label_step != 0 and index != len(labels) - 1:
            continue
        x = left + (chart_width * index / max(len(labels) - 1, 1))
        text_width = _text_size(draw, label, fonts["small"])[0]
        draw.text((x - text_width / 2, bottom + 20), label, fill=MUTED, font=fonts["small"])

    draw.text((left, HEIGHT - 78), f"Значения указаны в {unit}", fill=MUTED, font=fonts["label"])


def _render_pie(
    draw: ImageDraw.ImageDraw,
    labels: list[str],
    values: list[float],
    fonts: dict[str, ImageFont.ImageFont],
) -> None:
    total = sum(values)
    box = (110, 165, 670, 725)
    if total <= 0:
        _draw_empty(draw, fonts)
        return

    start = -90
    for index, value in enumerate(values):
        extent = 360 * value / total
        color = PALETTE[index % len(PALETTE)]
        draw.pieslice(box, start=start, end=start + extent, fill=color, outline=BG, width=3)
        start += extent

    legend_x = 760
    legend_y = 190
    for index, (label, value) in enumerate(zip(labels, values, strict=True)):
        y = legend_y + index * 48
        color = PALETTE[index % len(PALETTE)]
        percent = value / total * 100
        draw.rounded_rectangle((legend_x, y, legend_x + 24, y + 24), radius=4, fill=color)
        draw.text(
            (legend_x + 38, y - 2),
            f"{label}: {_format_number(value)} ({percent:.1f}%)",
            fill=TEXT,
            font=fonts["label"],
        )


def _draw_empty(draw: ImageDraw.ImageDraw, fonts: dict[str, ImageFont.ImageFont]) -> None:
    text = "Нет данных для построения графика"
    width, height = _text_size(draw, text, fonts["subtitle"])
    draw.text(
        ((WIDTH - width) / 2, (HEIGHT - height) / 2),
        text,
        fill=MUTED,
        font=fonts["subtitle"],
    )


def _nice_axis_max(value: float) -> float:
    if value <= 0:
        return 1
    magnitude = 10 ** math.floor(math.log10(value))
    normalized = value / magnitude
    if normalized <= 1:
        nice = 1
    elif normalized <= 2:
        nice = 2
    elif normalized <= 5:
        nice = 5
    else:
        nice = 10
    return nice * magnitude


def _format_number(value: float) -> str:
    if value >= 1000:
        return f"{value:,.0f}".replace(",", " ")
    if value == int(value):
        return str(int(value))
    return f"{value:.2f}"


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    env_font = os.getenv("CHART_FONT_PATH")
    candidates = []
    if env_font:
        candidates.append(Path(env_font))

    if os.name == "nt":
        candidates.extend(
            [
                Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
                Path("C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf"),
            ]
        )
    else:
        candidates.extend(
            [
                Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
                Path("/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/dejavu/DejaVuSans.ttf"),
            ]
        )

    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)

    return ImageFont.load_default()


def _text_size(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]
