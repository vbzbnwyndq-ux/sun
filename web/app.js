const TEXT = {
  live: "iFin 实时高频序列",
  ready: "已获取 iFin 高频序列",
  empty: "无匹配数据",
  loading: "获取中",
  failed: "失败",
  fileMode: "当前是本地文件打开模式，已自动连接 http://127.0.0.1:8765 后端。建议直接打开 http://127.0.0.1:8765/",
  scriptReady: "前端脚本已加载，等待获取",
  requestStart: "正在请求 iFin 高频序列",
  requestDone: "后端已返回",
  matched: "匹配结果",
  rowsUnit: "条",
  noRowsHint: "未匹配到股票，请检查代码/名称或交易日期",
  unavailable: "未返回",
  unavailableFields: "未返回字段",
  xAxis: "X轴：时间（北京时间）",
  yAxis: "Y轴",
};

const UNIT_BY_KEY = {
  price_change: "%",
  turnover_rate: "%",
  sell_volume: "股",
  buy_volume: "股",
  volume_ratio: "倍",
  change_ratio_accumulated: "%",
};

const DECIMALS_BY_UNIT = {
  "%": 2,
  "股": 0,
  "倍": 3,
  "值": 4,
};

const AUTO_REFRESH_MS = 60 * 1000;
const AUTO_REFRESH_CHECK_MS = 10 * 1000;
const STORAGE_KEY = "ifin.highFrequency.filters";

const state = {
  loading: false,
  lastAutoRefreshAt: 0,
  autoTimer: null,
};

const els = {
  dateInput: document.querySelector("#dateInput"),
  symbolsInput: document.querySelector("#symbolsInput"),
  runButton: document.querySelector("#runButton"),
  modeBadge: document.querySelector("#modeBadge"),
  statusText: document.querySelector("#statusText"),
  tableHead: document.querySelector("#tableHead"),
  signalsBody: document.querySelector("#signalsBody"),
  chartGrid: document.querySelector("#chartGrid"),
  countMetric: document.querySelector("#countMetric"),
  fieldMetric: document.querySelector("#fieldMetric"),
  missingMetric: document.querySelector("#missingMetric"),
  dateMetric: document.querySelector("#dateMetric"),
  refreshMetric: document.querySelector("#refreshMetric"),
  openModeNotice: document.querySelector("#openModeNotice"),
  analysisForm: document.querySelector("#analysisForm"),
  debugStatus: document.querySelector("#debugStatus"),
  queryContext: document.querySelector("#queryContext"),
};

const API_BASE = window.location.protocol === "file:" ? "http://127.0.0.1:8765" : "";

function setDebug(message) {
  if (els.debugStatus) els.debugStatus.textContent = `${message} ${new Date().toLocaleTimeString()}`;
}

function safeReadFilters() {
  try {
    return JSON.parse(window.localStorage.getItem(STORAGE_KEY) || "{}");
  } catch (_err) {
    return {};
  }
}

function safeSaveFilters() {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify({
      date: els.dateInput?.value || "",
      symbols: els.symbolsInput?.value || "",
    }));
  } catch (_err) {
    // localStorage can be unavailable in locked-down browser contexts.
  }
}

function chinaNowParts(now = new Date()) {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "Asia/Shanghai",
    weekday: "short",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  }).formatToParts(now);
  const byType = Object.fromEntries(parts.map((part) => [part.type, part.value]));
  const hour = Number(byType.hour === "24" ? "0" : byType.hour);
  return {
    date: `${byType.year}-${byType.month}-${byType.day}`,
    weekday: byType.weekday,
    seconds: hour * 3600 + Number(byType.minute) * 60 + Number(byType.second),
  };
}

function todayChinaIsoDate() {
  return chinaNowParts().date;
}

function isTradingSession(now = new Date()) {
  const parts = chinaNowParts(now);
  if (parts.weekday === "Sat" || parts.weekday === "Sun") return false;
  const morningStart = 9 * 3600 + 15 * 60;
  const morningEnd = 11 * 3600 + 30 * 60;
  const afternoonStart = 13 * 3600;
  const afternoonEnd = 15 * 3600;
  return (parts.seconds >= morningStart && parts.seconds <= morningEnd)
    || (parts.seconds >= afternoonStart && parts.seconds <= afternoonEnd);
}

function hasSymbols() {
  return Boolean(els.symbolsInput?.value.trim());
}

function setRefreshMetric(text) {
  if (els.refreshMetric) els.refreshMetric.textContent = text;
}

function restoreFilters() {
  const saved = safeReadFilters();
  if (els.dateInput) els.dateInput.value = saved.date || todayChinaIsoDate();
  if (els.symbolsInput && saved.symbols) els.symbolsInput.value = saved.symbols;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function encodeChartTooltip(series) {
  return escapeHtml(JSON.stringify(series));
}

function ensureChartTooltip() {
  let tooltip = document.querySelector("#chartHoverTooltip");
  if (!tooltip) {
    tooltip = document.createElement("div");
    tooltip.id = "chartHoverTooltip";
    tooltip.className = "chart-hover-tooltip";
    tooltip.hidden = true;
    document.body.appendChild(tooltip);
  }
  return tooltip;
}

function formatTooltipTime(value) {
  const match = String(value || "").match(/(\d{2}):(\d{2})(?::(\d{2}))?$/);
  if (!match) return String(value || "-");
  return `${match[1]}:${match[2]}:${match[3] || "00"}`;
}

function tooltipIndexFromMouse(event, svg, series) {
  const points = series.find((item) => item.points?.length)?.points || [];
  if (!points.length) return -1;
  const rect = svg.getBoundingClientRect();
  const padding = Number(svg.dataset.chartPadding || 46);
  const viewWidth = Number(svg.dataset.chartWidth || 560);
  const minX = Number(svg.dataset.chartMinX || 0);
  const maxX = Number(svg.dataset.chartMaxX || Math.max(points.length - 1, 1));
  const xSpan = maxX - minX || 1;
  const ratio = Math.min(Math.max((event.clientX - rect.left) / Math.max(rect.width, 1), 0), 1);
  const viewX = ratio * viewWidth;
  const innerRatio = Math.min(Math.max((viewX - padding) / Math.max(viewWidth - padding * 2, 1), 0), 1);
  const wantedX = minX + innerRatio * xSpan;
  let bestIndex = 0;
  let bestDistance = Infinity;
  for (let index = 0; index < points.length; index += 1) {
    const distance = Math.abs((points[index]?.x ?? index) - wantedX);
    if (distance < bestDistance) {
      bestDistance = distance;
      bestIndex = index;
    }
  }
  return bestIndex;
}

function setGuideLine(svg, index) {
  const series = JSON.parse(svg.dataset.chartTooltip || "[]");
  const points = series.find((item) => item.points?.length)?.points || [];
  const point = points[index];
  const line = svg.querySelector(".chart-hover-line");
  if (!point || !line) return;
  const padding = Number(svg.dataset.chartPadding || 46);
  const yPadding = Number(svg.dataset.chartYPadding || padding);
  const viewWidth = Number(svg.dataset.chartWidth || 560);
  const viewHeight = Number(svg.dataset.chartHeight || 210);
  const minX = Number(svg.dataset.chartMinX || 0);
  const maxX = Number(svg.dataset.chartMaxX || Math.max(points.length - 1, 1));
  const xSpan = maxX - minX || 1;
  const x = padding + (((point.x ?? index) - minX) / xSpan) * (viewWidth - padding * 2);
  line.setAttribute("x1", x.toFixed(1));
  line.setAttribute("x2", x.toFixed(1));
  line.setAttribute("y1", String(yPadding));
  line.setAttribute("y2", String(viewHeight - yPadding));
  line.classList.add("is-visible");
}

function hideGuideLines() {
  document.querySelectorAll(".chart-hover-line.is-visible").forEach((line) => line.classList.remove("is-visible"));
}

function showChartTooltip(event, svg) {
  const tooltip = ensureChartTooltip();
  const series = JSON.parse(svg.dataset.chartTooltip || "[]");
  const index = tooltipIndexFromMouse(event, svg, series);
  if (index < 0) return;
  setGuideLine(svg, index);
  const firstPoints = series.find((item) => item.points?.length)?.points || [];
  const time = firstPoints[index]?.time || "-";
  const valueByLabel = new Map();
  const rows = series
    .map((item) => {
      const point = item.points?.[Math.min(index, item.points.length - 1)];
      if (!point) return "";
      valueByLabel.set(item.label, Math.abs(point.y));
      return `<div class="tooltip-row"><span><i style="background:${escapeHtml(item.color)}"></i>${escapeHtml(item.label)}</span><strong>${escapeHtml(formatNumber(Math.abs(point.y), item.unit))}</strong></div>`;
    })
    .filter(Boolean)
    .join("");
  const buy = valueByLabel.get("外盘");
  const sell = valueByLabel.get("内盘");
  const diffRow = Number.isFinite(buy) && Number.isFinite(sell)
    ? `<div class="tooltip-row tooltip-diff"><span>差额</span><strong>${escapeHtml(formatNumber(buy - sell, "股"))}</strong></div>`
    : "";
  tooltip.innerHTML = `<div class="tooltip-time">${escapeHtml(formatTooltipTime(time))}</div>${rows}${diffRow}`;
  tooltip.hidden = false;
  const offset = 14;
  tooltip.style.left = `${event.clientX + offset}px`;
  tooltip.style.top = `${event.clientY + offset}px`;
}

function hideChartTooltip() {
  const tooltip = document.querySelector("#chartHoverTooltip");
  if (tooltip) tooltip.hidden = true;
  hideGuideLines();
}

function isMissing(value) {
  return value === null || value === undefined || value === "";
}

function formatNumber(value, unit = "值") {
  if (!Number.isFinite(value)) return "-";
  if (unit === "股" && Math.abs(value) >= 100000000) return `${(value / 100000000).toFixed(2)}亿`;
  if (unit === "股" && Math.abs(value) >= 10000) return `${(value / 10000).toFixed(2)}万`;
  const decimals = DECIMALS_BY_UNIT[unit] ?? 4;
  const text = Math.abs(value) >= 10000 && unit !== "股" ? value.toFixed(2) : Number(value.toFixed(decimals)).toString();
  return unit === "值" ? text : `${text}${unit}`;
}

function formatValue(value, unit = "值") {
  if (isMissing(value)) return `<span class="missing">${TEXT.unavailable}</span>`;
  if (Array.isArray(value)) return value.map((item) => formatValue(item, unit)).join(" / ");
  const numeric = Number(String(value).replace(/,/g, "").replace("%", ""));
  if (Number.isFinite(numeric) && String(value).trim() !== "") return escapeHtml(formatNumber(numeric, unit));
  return escapeHtml(value);
}

function fieldUnit(field) {
  if (UNIT_BY_KEY[field.key]) return UNIT_BY_KEY[field.key];
  const label = field.label || "";
  if (label.includes("率") || label.includes("涨跌幅")) return "%";
  if (label.includes("量") || label.includes("内盘") || label.includes("外盘")) return "股";
  return "值";
}

function numericPoints(points) {
  return (points || [])
    .map((point, index) => ({
      x: index,
      y: Number(String(point.value).replace(/,/g, "").replace("%", "")),
      time: String(point.time || ""),
    }))
    .filter((point) => Number.isFinite(point.y));
}

function toSecondsOfDay(time) {
  const match = String(time || "").match(/(\d{2}):(\d{2})(?::(\d{2}))?$/);
  if (!match) return null;
  return Number(match[1]) * 3600 + Number(match[2]) * 60 + Number(match[3] || 0);
}

function compressLunchBreak(seconds) {
  const afternoonStart = 13 * 3600;
  const lunchBreakSeconds = 90 * 60;
  return seconds >= afternoonStart ? seconds - lunchBreakSeconds : seconds;
}

function withSeconds(time, seconds) {
  const text = String(time || "");
  const prefix = text.replace(/(\d{2}):(\d{2})(?::\d{2})?$/, "");
  const match = text.match(/(\d{2}):(\d{2})(?::\d{2})?$/);
  if (!match) return text;
  return `${prefix}${match[1]}:${match[2]}:${String(seconds).padStart(2, "0")}`;
}

function displayPoints30s(points) {
  const expanded = [];
  points.forEach((point, index) => {
    const seconds = toSecondsOfDay(point.time);
    if (seconds === null) {
      expanded.push({ ...point, x: expanded.length });
      return;
    }
    expanded.push({ ...point, x: compressLunchBreak(seconds) });
    if (index < points.length - 1) {
      expanded.push({ ...point, x: compressLunchBreak(seconds + 30), time: withSeconds(point.time, 30) });
    }
  });
  return expanded;
}

function chartScale(points, width, height, padding) {
  const min = Math.min(...points.map((point) => point.y));
  const max = Math.max(...points.map((point) => point.y));
  const span = max - min || 1;
  const minX = Math.min(...points.map((point) => point.x));
  const maxX = Math.max(...points.map((point) => point.x));
  const xSpan = maxX - minX || 1;
  return {
    min,
    max,
    span,
    minX,
    maxX,
    x: (point) => padding + ((point.x - minX) / xSpan) * (width - padding * 2),
    y: (point) => height - padding - ((point.y - min) / span) * (height - padding * 2),
  };
}

function linePath(points, scale) {
  if (points.length === 1) {
    const x = scale.x(points[0]).toFixed(1);
    const y = scale.y(points[0]).toFixed(1);
    return `M${x},${y} L${Number(x) + 1},${y}`;
  }
  return points
    .map((point, index) => `${index === 0 ? "M" : "L"}${scale.x(point).toFixed(1)},${scale.y(point).toFixed(1)}`)
    .join(" ");
}

function combinedScale(seriesList, width, height, padding) {
  const allPoints = seriesList.flat();
  return chartScale(allPoints, width, height, padding);
}

function symmetricVolumeScale(points, width, height, xPadding, yPadding = xPadding) {
  const maxAbs = Math.max(...points.map((point) => Math.abs(point.y)), 1);
  const minX = Math.min(...points.map((point) => point.x));
  const maxX = Math.max(...points.map((point) => point.x));
  const xSpan = maxX - minX || 1;
  return {
    min: -maxAbs,
    max: maxAbs,
    span: maxAbs * 2,
    minX,
    maxX,
    x: (point) => xPadding + ((point.x - minX) / xSpan) * (width - xPadding * 2),
    y: (point) => height - yPadding - ((point.y + maxAbs) / (maxAbs * 2)) * (height - yPadding * 2),
  };
}

function timeLabel(value) {
  if (!value) return "-";
  const match = String(value).match(/(\d{2}):(\d{2})(?::(\d{2}))?$/);
  return match ? `${match[1]}:${match[2]}:${match[3] || "00"}` : String(value).slice(-8);
}

function minutesBetween(a, b) {
  const am = String(a || "").match(/(\d{2}):(\d{2})(?::\d{2})?$/);
  const bm = String(b || "").match(/(\d{2}):(\d{2})(?::\d{2})?$/);
  if (!am || !bm) return null;
  return Math.abs((Number(bm[1]) * 60 + Number(bm[2])) - (Number(am[1]) * 60 + Number(am[2])));
}

function renderSingleChart(row, field) {
  const points = numericPoints(row.series?.[field.key]);
  const unit = fieldUnit(field);
  const label = field.label || field.key;
  if (!points.length) return "";

  const width = 560;
  const height = 210;
  const padding = 46;
  const scale = chartScale(points, width, height, padding);
  const yTicks = [scale.min, scale.min + scale.span / 2, scale.max];
  const xTicks = [points[0], points[Math.floor(points.length / 2)], points[points.length - 1]];
  const yInterval = scale.span / 2;
  const xIntervalMinutes = minutesBetween(xTicks[0].time, xTicks[1].time);
  const xIntervalText = xIntervalMinutes === null ? `${Math.round((points.length - 1) / 2)} 个数据点` : `${xIntervalMinutes} 分钟`;
  const tooltipSeries = encodeChartTooltip([{ label, unit, color: "#087f5b", points }]);

  return `
    <div class="chart-panel">
      <div class="chart-heading">
        <h3>${escapeHtml(row.name)} ${escapeHtml(row.symbol)} · ${escapeHtml(label)}</h3>
      </div>
      <div class="axis-note">${TEXT.xAxis}；${TEXT.yAxis}：${escapeHtml(label)}（${escapeHtml(unit)}）</div>
      <div class="axis-note">刻度间隔：X轴约 ${escapeHtml(xIntervalText)}；Y轴约 ${escapeHtml(formatNumber(yInterval, unit))}</div>
      <svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" role="img" aria-label="${escapeHtml(label)}走势" data-chart-tooltip="${tooltipSeries}" data-chart-width="${width}" data-chart-height="${height}" data-chart-padding="${padding}" data-chart-min-x="${scale.minX}" data-chart-max-x="${scale.maxX}">
        <line class="chart-axis" x1="${padding}" y1="${height - padding}" x2="${width - padding}" y2="${height - padding}"></line>
        <line class="chart-axis" x1="${padding}" y1="${padding}" x2="${padding}" y2="${height - padding}"></line>
        ${yTicks
          .map((tick) => {
            const y = scale.y({ x: 0, y: tick });
            return `<line class="chart-grid-line" x1="${padding}" y1="${y.toFixed(1)}" x2="${width - padding}" y2="${y.toFixed(1)}"></line><text class="chart-label" x="4" y="${(y + 4).toFixed(1)}">${escapeHtml(formatNumber(tick, unit))}</text>`;
          })
          .join("")}
        ${xTicks
          .map((point) => {
            const x = scale.x(point);
            return `<text class="chart-label" x="${(x - 18).toFixed(1)}" y="${height - 8}">${escapeHtml(timeLabel(point.time))}</text>`;
          })
          .join("")}
        <path class="chart-line" d="${linePath(points, scale)}"></path>
        <line class="chart-hover-line" x1="${padding}" y1="${padding}" x2="${padding}" y2="${height - padding}"></line>
      </svg>
    </div>
  `;
}

function renderBuySellChart(row) {
  const sellPoints = displayPoints30s(numericPoints(row.series?.sell_volume)).map((point) => ({ ...point, y: -Math.abs(point.y) }));
  const buyPoints = displayPoints30s(numericPoints(row.series?.buy_volume)).map((point) => ({ ...point, y: Math.abs(point.y) }));
  if (!sellPoints.length && !buyPoints.length) return "";

  const width = 1280;
  const height = 320;
  const padding = 0;
  const labelPadding = 58;
  const scale = symmetricVolumeScale([...sellPoints, ...buyPoints], width, height, padding, labelPadding);
  const referencePoints = buyPoints.length >= sellPoints.length ? buyPoints : sellPoints;
  const yTicks = [scale.min, 0, scale.max];
  const xTicks = [referencePoints[0], referencePoints[Math.floor(referencePoints.length / 2)], referencePoints[referencePoints.length - 1]];
  const xIntervalMinutes = minutesBetween(xTicks[0].time, xTicks[1].time);
  const xIntervalText = xIntervalMinutes === null ? `${Math.round((referencePoints.length - 1) / 2)} 个数据点` : `${xIntervalMinutes} 分钟`;
  const zeroY = scale.y({ x: 0, y: 0 });
  const tooltipSeries = encodeChartTooltip([
    { label: "外盘", unit: "股", color: "#c92a2a", points: buyPoints },
    { label: "内盘", unit: "股", color: "#087f5b", points: sellPoints },
  ]);

  return `
    <div class="chart-panel chart-panel-wide">
      <div class="chart-heading">
        <h3>${escapeHtml(row.name)} ${escapeHtml(row.symbol)} · 内盘/外盘对照</h3>
      </div>
      <div class="chart-legend">
        <span><i class="legend-swatch legend-buy"></i>外盘</span>
        <span><i class="legend-swatch legend-sell"></i>内盘</span>
      </div>
      <div class="axis-note">${TEXT.xAxis}；${TEXT.yAxis}：外盘向上、内盘向下（股）</div>
      <div class="axis-note">刻度间隔：X轴约 ${escapeHtml(xIntervalText)}；悬浮点间隔 30 秒；纵轴按当前内外盘峰值自适应</div>
      <svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" role="img" aria-label="内盘外盘走势对照" data-chart-tooltip="${tooltipSeries}" data-chart-width="${width}" data-chart-height="${height}" data-chart-padding="${padding}" data-chart-y-padding="${labelPadding}" data-chart-min-x="${scale.minX}" data-chart-max-x="${scale.maxX}">
        <line class="chart-axis" x1="0" y1="${height - labelPadding}" x2="${width}" y2="${height - labelPadding}"></line>
        <line class="chart-axis" x1="0" y1="${labelPadding}" x2="0" y2="${height - labelPadding}"></line>
        <line class="chart-zero-line" x1="0" y1="${zeroY.toFixed(1)}" x2="${width}" y2="${zeroY.toFixed(1)}"></line>
        ${yTicks
          .map((tick) => {
            const y = scale.y({ x: 0, y: tick });
            const label = tick < 0 ? `内 ${formatNumber(Math.abs(tick), "股")}` : tick > 0 ? `外 ${formatNumber(tick, "股")}` : "0股";
            return `<line class="chart-grid-line" x1="0" y1="${y.toFixed(1)}" x2="${width}" y2="${y.toFixed(1)}"></line><text class="chart-label chart-label-bg" x="4" y="${(y + 4).toFixed(1)}">${escapeHtml(label)}</text>`;
          })
          .join("")}
        ${xTicks
          .map((point) => {
            const x = scale.x(point);
            return `<text class="chart-label" x="${Math.max(0, Math.min(width - 38, x - 18)).toFixed(1)}" y="${height - 8}">${escapeHtml(timeLabel(point.time))}</text>`;
          })
          .join("")}
        ${sellPoints.length ? `<path class="chart-line chart-line-sell" d="${linePath(sellPoints, scale)}"></path>` : ""}
        ${buyPoints.length ? `<path class="chart-line chart-line-buy" d="${linePath(buyPoints, scale)}"></path>` : ""}
        <line class="chart-hover-line" x1="0" y1="${labelPadding}" x2="0" y2="${height - labelPadding}"></line>
      </svg>
    </div>
  `;
}

function renderCharts(rows, fields) {
  if (!els.chartGrid) return;
  const chartableFields = fields.filter((field) => field.indicator && !["sell_volume", "buy_volume"].includes(field.key));
  const charts = rows.flatMap((row) => [
    renderBuySellChart(row),
    ...chartableFields.map((field) => renderSingleChart(row, field)),
  ].filter(Boolean));
  els.chartGrid.innerHTML = charts.length
    ? charts.join("")
    : `<div class="chart-panel"><h3>走势图表</h3><div class="chart-empty">${TEXT.unavailable}</div></div>`;
}

function renderQueryContext(context) {
  if (!els.queryContext) return;
  if (!context) {
    els.queryContext.hidden = true;
    els.queryContext.innerHTML = "";
    return;
  }
  els.queryContext.hidden = false;
  els.queryContext.innerHTML = `
    <strong>命令结果</strong>
    <span>endpoint: ${escapeHtml(context.endpoint || "-")}</span>
    <span>codes: ${escapeHtml(context.codes || "-")}</span>
    <span>start: ${escapeHtml(context.starttime || "-")}</span>
    <span>end: ${escapeHtml(context.endtime || "-")}</span>
  `;
}

function render(payload) {
  const rows = payload.results || [];
  const fields = payload.fields || [];
  const unavailableCount = payload.unavailable_fields ? payload.unavailable_fields.length : 0;

  els.countMetric.textContent = rows.length;
  els.fieldMetric.textContent = fields.length;
  els.missingMetric.textContent = unavailableCount;
  els.dateMetric.textContent = payload.trade_date || "-";
  els.modeBadge.textContent = TEXT.live;
  els.statusText.textContent = rows.length ? TEXT.ready : TEXT.empty;
  els.tableHead.innerHTML = fields.map((field) => `<th>${escapeHtml(field.label)}</th>`).join("");
  renderQueryContext(payload.query_context);

  if (!rows.length) {
    els.signalsBody.innerHTML = `<tr><td colspan="${Math.max(fields.length, 1)}">${TEXT.noRowsHint}</td></tr>`;
    if (els.chartGrid) els.chartGrid.innerHTML = "";
    return;
  }

  renderCharts(rows, fields);
  els.signalsBody.innerHTML = rows
    .map((row) => {
      const cells = fields.map((field) => {
        if (field.key === "stock") return `<td><strong>${escapeHtml(row.name)}</strong><span class="stock-code">${escapeHtml(row.symbol)}</span></td>`;
        if (field.key === "price_change") return `<td>${formatValue(row.close)}<span class="stock-code">${formatValue(row.pct_chg, "%")}</span></td>`;
        return `<td>${formatValue(row.values ? row.values[field.key] : "", fieldUnit(field))}</td>`;
      });
      return `<tr>${cells.join("")}</tr>`;
    })
    .join("");
}

async function runAnalysis(eventOrOptions) {
  const isEvent = eventOrOptions && typeof eventOrOptions.preventDefault === "function";
  if (isEvent) eventOrOptions.preventDefault();
  const options = isEvent ? { userInitiated: true } : (eventOrOptions || {});
  const userInitiated = options.userInitiated !== false;
  if (state.loading) return;
  if (!userInitiated && !hasSymbols()) {
    setRefreshMetric("等待股票");
    setDebug("自动刷新等待股票代码或名称");
    return;
  }
  state.loading = true;
  if (!userInitiated) state.lastAutoRefreshAt = Date.now();
  els.runButton.disabled = true;
  els.statusText.textContent = `${TEXT.loading} - ${new Date().toLocaleTimeString()}`;
  try {
    safeSaveFilters();
    const params = new URLSearchParams();
    if (els.dateInput.value) params.set("date", els.dateInput.value);
    if (els.symbolsInput.value.trim()) params.set("symbols", els.symbolsInput.value.trim());
    const url = `${API_BASE}/api/analyze?${params.toString()}`;
    setDebug(`${TEXT.requestStart}: ${url}`);
    const resp = await fetch(url, { cache: "no-store" });
    const payload = await resp.json().catch(() => ({}));
    if (!resp.ok) throw new Error(payload.error || `HTTP ${resp.status}`);
    const unavailableCount = payload.unavailable_fields ? payload.unavailable_fields.length : 0;
    setDebug(`${TEXT.requestDone}: ${TEXT.matched} ${payload.count || 0} ${TEXT.rowsUnit}; ${TEXT.unavailableFields} ${unavailableCount}`);
    render(payload);
    state.lastAutoRefreshAt = Date.now();
    setRefreshMetric(new Date().toLocaleTimeString());
    if (userInitiated) document.querySelector(".table-section")?.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (err) {
    els.statusText.textContent = `${TEXT.failed}: ${err.message}`;
    setDebug(`${TEXT.failed}: ${err.message}`);
  } finally {
    state.loading = false;
    els.runButton.disabled = false;
  }
}

function tickAutoRefresh() {
  if (!hasSymbols()) {
    setRefreshMetric("等待股票");
    return;
  }
  if (!isTradingSession()) {
    setRefreshMetric("非交易时段");
    return;
  }
  if (state.loading) return;
  if (Date.now() - state.lastAutoRefreshAt < AUTO_REFRESH_MS) return;
  runAnalysis({ userInitiated: false });
}

function startAutoRefresh() {
  if (state.autoTimer) window.clearInterval(state.autoTimer);
  state.autoTimer = window.setInterval(tickAutoRefresh, AUTO_REFRESH_CHECK_MS);
  tickAutoRefresh();
}

function init() {
  if (!els.runButton || !els.statusText) return;
  restoreFilters();
  els.statusText.textContent = "请输入股票代码或名称后获取";
  setDebug(TEXT.scriptReady);
  if (window.location.protocol === "file:" && els.openModeNotice) {
    els.openModeNotice.hidden = false;
    els.openModeNotice.textContent = TEXT.fileMode;
  }
  els.runButton.addEventListener("click", runAnalysis);
  if (els.analysisForm) els.analysisForm.addEventListener("submit", runAnalysis);
  els.dateInput?.addEventListener("change", safeSaveFilters);
  els.symbolsInput?.addEventListener("input", safeSaveFilters);
  startAutoRefresh();
  document.addEventListener("mousemove", (event) => {
    const panel = event.target.closest?.(".chart-panel");
    const svg = panel?.querySelector?.("svg[data-chart-tooltip]");
    if (!svg) {
      hideChartTooltip();
      return;
    }
    showChartTooltip(event, svg);
  });
  document.addEventListener("mouseleave", hideChartTooltip);
}

window.addEventListener("error", (event) => setDebug(`${TEXT.failed}: ${event.message}`));

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
