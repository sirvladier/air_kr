const form = document.querySelector("#chart-form");
const submitButton = document.querySelector("#submit-button");
const statusChip = document.querySelector("#service-status");
const message = document.querySelector("#message");
const summary = document.querySelector("#result-summary");
const resultCount = document.querySelector("#result-count");
const chartImage = document.querySelector("#chart-image");
const emptyState = document.querySelector("#empty-state");
const tableBody = document.querySelector("#data-table tbody");

const metricLabels = {
  revenue: "Выручка",
  orders_count: "Количество заказов",
  average_check: "Средний чек",
  cancelled_orders: "Отмененные заказы",
};

const groupLabels = {
  day: "по дням",
  week: "по неделям",
  month: "по месяцам",
  category: "по категориям",
};

async function checkStatus() {
  try {
    const response = await fetch("/api/v1/charts/status");
    if (!response.ok) throw new Error("Service unavailable");
    statusChip.textContent = "Сервис доступен";
    statusChip.classList.add("is-ok");
  } catch {
    statusChip.textContent = "Сервис недоступен";
    statusChip.classList.add("is-error");
  }
}

function getPayload() {
  const formData = new FormData(form);
  return {
    period_from: formData.get("period_from"),
    period_to: formData.get("period_to"),
    metric: formData.get("metric"),
    group_by: formData.get("group_by"),
    category: formData.get("category") || "all",
    chart_type: formData.get("chart_type"),
  };
}

function setMessage(text, variant = "error") {
  message.textContent = text;
  message.hidden = false;
  message.classList.toggle("is-info", variant === "info");
}

function clearMessage() {
  message.hidden = true;
  message.textContent = "";
  message.classList.remove("is-info");
}

function setLoading(isLoading) {
  submitButton.disabled = isLoading;
  submitButton.textContent = isLoading ? "Строим график..." : "Построить график";
}

function renderTable(points, unit) {
  tableBody.innerHTML = "";
  const fragment = document.createDocumentFragment();

  points.forEach((point) => {
    const row = document.createElement("tr");
    const labelCell = document.createElement("td");
    const valueCell = document.createElement("td");

    labelCell.textContent = point.label;
    valueCell.textContent = `${formatNumber(point.value)} ${unit}`;

    row.append(labelCell, valueCell);
    fragment.append(row);
  });

  tableBody.append(fragment);
}

function formatNumber(value) {
  return new Intl.NumberFormat("ru-RU", {
    maximumFractionDigits: 2,
  }).format(value);
}

function extractErrorMessage(payload, fallback) {
  const detail = payload?.detail || payload;
  return detail?.message || fallback;
}

async function submitChart(event) {
  event.preventDefault();
  clearMessage();
  setLoading(true);

  const payload = getPayload();

  try {
    const response = await fetch("/api/v1/charts/render", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(
        extractErrorMessage(result, "Не удалось построить график")
      );
    }

    chartImage.src = `data:${result.mime_type};base64,${result.image_base64}`;
    chartImage.hidden = false;
    emptyState.hidden = true;

    const metric = metricLabels[payload.metric] || result.analytics.metric.label;
    const group = groupLabels[payload.group_by] || payload.group_by;
    summary.textContent = `${metric}, ${group}, ${payload.period_from} - ${payload.period_to}`;
    resultCount.textContent = `${result.analytics.data.length} точек`;
    renderTable(result.analytics.data, result.analytics.metric.unit);
  } catch (error) {
    chartImage.hidden = true;
    emptyState.hidden = false;
    resultCount.textContent = "0 точек";
    tableBody.innerHTML = "";
    summary.textContent = "Запрос не был завершен успешно.";
    setMessage(error.message);
  } finally {
    setLoading(false);
  }
}

form.addEventListener("submit", submitChart);
checkStatus();
