"use strict";

// The view consumes the public run contract only. Add metric descriptors or
// series descriptors in a worker to expose new values without editing the UI.
(() => {
  const $ = (id) => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  const state = {
    runId: params.get("run"), entityId: params.get("entity"), runs: [],
    detail: null, entityData: null, paused: false, busy: false,
    generation: 0, controller: null, lastSuccess: null, equityField: "equity",
    extraField: null, currency: "ден. ед.", showRuonia: false,
  };
  try { state.showRuonia = localStorage.getItem("alpha-view-ruonia") === "true"; } catch (_) { /* Storage is optional. */ }
  const STATUS = {
    queued: "В очереди", pending: "Ожидание", running: "Вычисляется",
    completed: "Завершён", succeeded: "Завершён", failed: "Ошибка",
    cancelled: "Остановлен", canceled: "Остановлен", cancelling: "Останавливается", paused: "Приостановлен",
    interrupted: "Прерван", stale: "Нет обновлений",
  };
  const FINAL = new Set(["completed", "succeeded", "failed", "cancelled", "canceled", "interrupted"]);
  const DEFAULT_METRICS = [
    { key: "holdings_mean", label: "Бумаг в среднем", unit: "number" },
    { key: "universe_max", label: "Юниверс, макс.", unit: "integer" },
    { key: "max_abs_weight_mean", label: "Макс. вес акции, средний", unit: "percent" },
    { key: "pnl", label: "Чистый PnL", unit: "money" },
    { key: "total_return", label: "Доходность", unit: "percent" },
    { key: "sharpe", label: "Sharpe", unit: "number" },
    { key: "max_drawdown", label: "Макс. просадка", unit: "percent" },
    { key: "pnl_per_turnover_bps", label: "PnL / оборот", unit: "bps" },
    { key: "turnover_total", label: "Полный оборот", unit: "money" },
    { key: "cagr", label: "CAGR", unit: "percent" },
    { key: "n_bars", label: "Шагов", unit: "integer" },
  ];
  const CARD_KEYS = ["total_return", "sharpe", "max_drawdown", "pnl_per_turnover_bps", "turnover_total"];
  const CORE_SERIES = new Set(["time", "net_return", "turnover", "equity", "pnl", "total_return", "drawdown", "turnover_cash"]);
  const numberFormat = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 2 });
  const integerFormat = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 0 });
  const compactFormat = new Intl.NumberFormat("ru-RU", { notation: "compact", maximumFractionDigits: 2 });
  const dateFormat = new Intl.DateTimeFormat("ru-RU", { day: "2-digit", month: "short", year: "numeric" });
  const shortDateFormat = new Intl.DateTimeFormat("ru-RU", { month: "short", year: "2-digit" });
  const clockFormat = new Intl.DateTimeFormat("ru-RU", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  const finite = (value) => typeof value === "number" && Number.isFinite(value);
  const element = (tag, className, value) => {
    const result = document.createElement(tag);
    if (className) result.className = className;
    if (value !== undefined && value !== null) result.textContent = String(value);
    return result;
  };
  const svgElement = (tag, attrs = {}, value) => {
    const result = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, val] of Object.entries(attrs)) result.setAttribute(key, String(val));
    if (value !== undefined) result.textContent = String(value);
    return result;
  };
  function format(value, unit = "number", compact = false) {
    if (!finite(value)) return "—";
    const printer = compact && Math.abs(value) >= 10000 ? compactFormat : numberFormat;
    if (unit === "percent") return numberFormat.format(value * 100) + "%";
    if (unit === "bps") return numberFormat.format(value) + " bps";
    if (unit === "integer") return integerFormat.format(value);
    return printer.format(value);
  }
  function parsedTime(value) {
    if (value === null || value === undefined || value === "") return null;
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? null : date;
  }
  function dateLabel(value, short = false) {
    const date = parsedTime(value);
    return date ? (short ? shortDateFormat : dateFormat).format(date) : String(value ?? "—");
  }
  function updateUrl() {
    const url = new URL(location.href);
    if (state.runId) url.searchParams.set("run", state.runId); else url.searchParams.delete("run");
    if (state.entityId) url.searchParams.set("entity", state.entityId); else url.searchParams.delete("entity");
    history.replaceState(null, "", url);
  }
  function descriptors() {
    const definitions = new Map(DEFAULT_METRICS.map((item) => [item.key, { ...item }]));
    for (const item of state.detail?.metric_definitions || []) {
      if (item && typeof item.key === "string") definitions.set(item.key, { ...definitions.get(item.key), ...item });
    }
    return definitions;
  }
  function statusClass(status) {
    return status === "succeeded" ? "completed" : Object.hasOwn(STATUS, status) ? status : "";
  }
  function selectRun(id) {
    if (id === state.runId) return;
    state.runId = id;
    state.entityId = null;
    state.detail = null;
    state.entityData = null;
    state.extraField = null;
    $("entity-content").hidden = true;
    $("workspace").hidden = true;
    updateUrl();
    renderRuns();
    refresh();
  }
  function selectEntity(id) {
    if (id === state.entityId) return;
    state.entityId = id;
    state.entityData = null;
    state.extraField = null;
    $("entity-content").hidden = true;
    $("entity-name").textContent = state.detail?.entities?.find((item) => item.id === id)?.label || id;
    updateUrl();
    renderEntities();
    renderComparison();
    refresh();
  }
  function renderRuns() {
    $("run-count").textContent = state.runs.length;
    const fragment = document.createDocumentFragment();
    for (const run of state.runs) {
      const button = element("button", "run-item" + (run.id === state.runId ? " active" : ""));
      button.type = "button";
      button.setAttribute("aria-pressed", String(run.id === state.runId));
      button.append(element("span", "run-item-name", run.name || run.id));
      const meta = element("span", "run-item-meta");
      meta.append(element("span", "status-dot " + statusClass(run.status)));
      meta.append(element("span", "", run.stale ? "Давно нет прогресса" : STATUS[run.status] || run.status || "Ожидание"));
      button.append(meta);
      button.addEventListener("click", () => selectRun(run.id));
      fragment.append(button);
    }
    if (!state.runs.length) fragment.append(element("p", "muted sidebar-empty", "Пока нет экспериментов"));
    $("runs-list").replaceChildren(fragment);
  }
  function sortedEntities() {
    return [...(state.detail?.entities || [])].sort((a, b) => (b.kind === "pool") - (a.kind === "pool"));
  }
  function renderEntities() {
    const entities = sortedEntities();
    $("entity-count").textContent = entities.length;
    const fragment = document.createDocumentFragment();
    for (const entity of entities) {
      const button = element("button", "entity-item" + (entity.id === state.entityId ? " active" : ""));
      button.type = "button";
      button.setAttribute("aria-pressed", String(entity.id === state.entityId));
      const icon = element("span", "entity-icon", entity.kind === "pool" ? "Σ" : "α");
      icon.setAttribute("aria-hidden", "true");
      button.append(icon, element("span", "entity-item-label", entity.label || entity.id));
      if (entity.kind === "pool") button.append(element("span", "pool-tag", "ПУЛ"));
      button.addEventListener("click", () => selectEntity(entity.id));
      fragment.append(button);
    }
    if (!entities.length) fragment.append(element("p", "muted sidebar-empty", "Ожидаем результаты"));
    $("entities-list").replaceChildren(fragment);
  }
  function renderRun() {
    const run = state.detail.run;
    const config = run.config || {};
    state.currency = typeof config.currency === "string" && config.currency ? config.currency : "ден. ед.";
    $("empty-state").hidden = true;
    $("workspace").hidden = false;
    $("run-id").textContent = run.id;
    $("run-name").textContent = run.name || run.id;
    document.title = (run.name || run.id) + " · Alpha View";
    $("run-status").textContent = STATUS[run.status] || run.status || "Ожидание";
    $("run-status").className = "badge " + statusClass(run.status);
    $("demo-badge").hidden = config.synthetic !== true;
    $("run-updated").textContent = run.created_at ? "Создан " + dateLabel(run.created_at) : "";
    $("partial-notice").hidden = ["completed", "succeeded"].includes(run.status);
    $("partial-notice").textContent = FINAL.has(run.status)
      ? "Неполные результаты · расчёт остановлен"
      : "Предварительные метрики · расчёт продолжается";
    const runError = typeof run.error === "string" ? run.error : run.error?.message;
    $("run-alert").hidden = !run.stale && !runError;
    $("run-alert").textContent = runError
      ? "Расчёт сообщил об ошибке: " + runError
      : run.stale ? "Давно нет сигнала от рабочего процесса. Показаны последние сохранённые результаты; состояние расчёта требует проверки." : "";
    const progress = run.progress || {};
    const percent = finite(progress.total) && progress.total > 0 && finite(progress.current)
      ? Math.min(100, Math.max(0, progress.current / progress.total * 100)) : null;
    $("progress-message").textContent = progress.message || (FINAL.has(run.status) ? STATUS[run.status] || "Расчёт завершён" : "Ожидание прогресса");
    $("progress-value").textContent = percent === null ? "" : Math.round(percent) + "%";
    if (percent === null && !FINAL.has(run.status)) $("run-progress").removeAttribute("value");
    else $("run-progress").value = percent ?? (run.status === "completed" || run.status === "succeeded" ? 100 : 0);
    const context = document.createDocumentFragment();
    function addContext(label, value) {
      if (value === undefined || value === null || value === "") return;
      const item = element("span");
      item.append(element("span", "context-label", label), document.createTextNode(String(value)));
      context.append(item);
    }
    const start = config.start || config.start_date;
    const end = config.end || config.end_date;
    if (start || end) addContext("Период", (start ? dateLabel(start) : "…") + " — " + (end ? dateLabel(end) : "…"));
    if (finite(config.initial_capital)) addContext("Начальный капитал", format(config.initial_capital, "money", true) + " " + state.currency);
    if (finite(config.commission_bps)) addContext("Комиссия", format(config.commission_bps, "bps"));
    if (typeof config.protocol_id === "string") addContext("Протокол", config.protocol_id);
    if (typeof config.universe === "string") addContext("Универсум", config.universe);
    $("run-context").replaceChildren(context);
    $("run-context").hidden = !context.childNodes.length && !$("run-context").childNodes.length;
    renderEntities();
    renderComparison();
  }
  function renderComparison() {
    const entities = sortedEntities();
    const definitions = [...descriptors().values()].filter((definition) =>
      DEFAULT_METRICS.some((item) => item.key === definition.key) || entities.some((item) => finite(item.metrics?.[definition.key])));
    const head = element("tr");
    head.append(element("th", "", "Альфа / портфель"));
    for (const definition of definitions) {
      const th = element("th", "", definition.label || definition.key);
      th.scope = "col";
      if (definition.description) th.title = definition.description;
      head.append(th);
    }
    $("comparison-table").tHead.replaceChildren(head);
    const body = document.createDocumentFragment();
    for (const entity of entities) {
      const row = element("tr", entity.id === state.entityId ? "selected" : "");
      const nameCell = element("td");
      const button = element("button", "table-entity", entity.label || entity.id);
      button.type = "button";
      button.title = entity.label || entity.id;
      button.setAttribute("aria-label", "Открыть " + (entity.label || entity.id));
      nameCell.append(button);
      if (entity.kind === "pool") nameCell.append(element("span", "table-kind", "ПУЛ"));
      row.append(nameCell);
      for (const definition of definitions) {
        const value = entity.metrics?.n_bars === 0 && definition.key !== "n_bars"
          ? null : entity.metrics?.[definition.key];
        const colored = ["pnl", "total_return", "max_drawdown", "pnl_per_turnover_bps"].includes(definition.key);
        const cell = element("td", colored && finite(value) && value !== 0 ? value > 0 ? "positive" : "negative" : "", format(value, definition.unit, true));
        if (finite(value)) cell.title = format(value, definition.unit) + (definition.unit === "money" ? " " + state.currency : "");
        row.append(cell);
      }
      row.addEventListener("click", () => selectEntity(entity.id));
      body.append(row);
    }
    $("comparison-table").tBodies[0].replaceChildren(body);
    $("comparison-count").textContent = entities.length;
  }
  function renderCards(entity) {
    const fragment = document.createDocumentFragment();
    const definitions = descriptors();
    const descriptions = {
      total_return: "За опубликованный период", sharpe: "С учётом частоты наблюдений",
      max_drawdown: "От максимума капитала", pnl_per_turnover_bps: "Чистый PnL / покупки и продажи",
      turnover_total: "Покупки + продажи · " + state.currency,
    };
    for (const key of CARD_KEYS) {
      const definition = definitions.get(key);
      const value = entity.metrics?.[key];
      const card = element("article", "metric-card");
      const colored = key !== "turnover_total";
      const valueClass = colored && finite(value) && value !== 0 ? value > 0 ? " positive" : " negative" : "";
      card.append(element("h3", "metric-label", definition.label), element("p", "metric-value" + valueClass, format(value, definition.unit, true)), element("p", "metric-description", descriptions[key]));
      if (finite(value)) card.title = format(value, definition.unit) + (definition.unit === "money" ? " " + state.currency : "");
      fragment.append(card);
    }
    $("metric-cards").replaceChildren(fragment);
  }

  // Dependency-free SVG chart. Its inputs are ordinary contract field names;
  // registering a series never requires a separate chart implementation.
  let chartCounter = 0;
  class SeriesChart {
    constructor(containerId, options) {
      this.container = $(containerId);
      this.options = options;
      this.rows = [];
      this.id = "chart-fill-" + (++chartCounter);
      this.signature = null;
      this.container.tabIndex = 0;
      this.container.addEventListener("keydown", (event) => {
        if (!this.validPoints?.length || !["ArrowLeft", "ArrowRight", "Home", "End", "Escape"].includes(event.key)) return;
        event.preventDefault();
        if (event.key === "Escape") { this.hideTooltip(); return; }
        const current = this.hoverIndex ?? 0;
        const next = event.key === "Home" ? 0 : event.key === "End" ? this.validPoints.length - 1 : current + (event.key === "ArrowRight" ? 1 : -1);
        this.showPoint(Math.max(0, Math.min(this.validPoints.length - 1, next)));
      });
      this.container.addEventListener("blur", () => this.hideTooltip());
      if (typeof ResizeObserver !== "undefined") {
        this.observer = new ResizeObserver(() => this.draw());
        this.observer.observe(this.container);
      } else window.addEventListener("resize", () => this.draw());
    }
    setData(rows, options = {}) {
      this.options = { ...this.options, ...options };
      const signature = JSON.stringify([rows.map((row) => [row.time, row[this.options.key], row[this.options.comparison?.key]]), this.options]);
      this.rows = rows;
      if (signature !== this.signature) {
        this.signature = signature;
        this.draw();
      }
    }
    draw() {
      const width = this.container.clientWidth;
      const height = this.container.clientHeight;
      if (!width || !height) return;
      const { key, unit, color, label, comparison, zeroTop = false, zeroBase = false } = this.options;
      const values = this.rows.flatMap((row) => comparison ? [row[key], row[comparison.key]] : [row[key]]).filter(finite);
      if (!values.length) {
        this.container.replaceChildren(element("div", "chart-empty", "Временной ряд ещё не опубликован"));
        this.container.setAttribute("aria-label", label + ": нет данных");
        this.validPoints = [];
        return;
      }
      let min = Math.min(...values), max = Math.max(...values);
      if (zeroTop) { max = Math.max(0, max); min = Math.min(min, -0.001); }
      if (zeroBase) { min = Math.min(0, min); max = Math.max(0, max); }
      if (min === max) { const pad = Math.max(Math.abs(min) * 0.03, unit === "percent" ? 0.001 : 1); min -= pad; max += pad; }
      else { const pad = (max - min) * 0.09; min -= zeroBase && min === 0 ? 0 : pad; max += zeroTop && max === 0 ? 0 : pad; }
      const longestTick = Math.max(...Array.from({ length: 5 }, (_, i) => format(max - (max - min) * i / 4, unit, true).length));
      const left = Math.max(width < 450 ? 60 : 72, Math.min(125, longestTick * 6.5 + 14));
      const right = 23, top = 22, bottom = 34;
      const plotWidth = Math.max(1, width - left - right), plotHeight = Math.max(1, height - top - bottom);
      const times = this.rows.map((row) => parsedTime(row.time)?.getTime());
      const useTime = times.every((value) => finite(value)) && times.every((value, index) => index === 0 || value >= times[index - 1]) && times[times.length - 1] > times[0];
      const x = (index) => left + (useTime ? (times[index] - times[0]) / (times[times.length - 1] - times[0]) : this.rows.length > 1 ? index / (this.rows.length - 1) : 0.5) * plotWidth;
      const y = (value) => top + (max - value) / (max - min) * plotHeight;
      const svg = svgElement("svg", { viewBox: `0 0 ${width} ${height}`, "aria-hidden": "true" });
      const defs = svgElement("defs");
      const gradient = svgElement("linearGradient", { id: this.id, x1: 0, x2: 0, y1: 0, y2: 1 });
      gradient.append(svgElement("stop", { offset: "0%", "stop-color": color, "stop-opacity": zeroTop ? 0.03 : 0.20 }), svgElement("stop", { offset: "100%", "stop-color": color, "stop-opacity": zeroTop ? 0.19 : 0.01 }));
      defs.append(gradient);
      svg.append(defs);
      for (let index = 0; index < 5; index++) {
        const value = max - (max - min) * index / 4;
        const py = y(value);
        svg.append(svgElement("line", { x1: left, x2: width - right, y1: py, y2: py, stroke: "#dce3ec", "stroke-dasharray": "3 5" }));
        svg.append(svgElement("text", { x: left - 10, y: py + 3, "text-anchor": "end", class: "chart-axis-label" }, format(Math.abs(value) < 1e-10 ? 0 : value, unit, true)));
      }
      const tickCount = width < 450 ? 3 : 5;
      for (let index = 0; index < tickCount; index++) {
        const rowIndex = Math.round(index / (tickCount - 1) * (this.rows.length - 1));
        if (index > 0 && rowIndex === Math.round((index - 1) / (tickCount - 1) * (this.rows.length - 1))) continue;
        svg.append(svgElement("text", { x: x(rowIndex), y: height - 10, "text-anchor": index === 0 ? "start" : index === tickCount - 1 ? "end" : "middle", class: "chart-axis-label" }, dateLabel(this.rows[rowIndex].time, width < 650)));
      }
      const baseline = y(zeroTop || zeroBase ? Math.max(min, Math.min(max, 0)) : min);
      const segments = [];
      let segment = [];
      this.validPoints = [];
      this.rows.forEach((row, index) => {
        if (finite(row[key])) {
          const point = { x: x(index), y: y(row[key]), row, value: row[key] };
          segment.push(point);
          this.validPoints.push(point);
        } else if (segment.length) { segments.push(segment); segment = []; }
      });
      if (segment.length) segments.push(segment);
      for (const points of segments) {
        const path = points.map((point, index) => `${index ? "L" : "M"}${point.x.toFixed(2)},${point.y.toFixed(2)}`).join(" ");
        const area = path + ` L${points[points.length - 1].x},${baseline} L${points[0].x},${baseline} Z`;
        svg.append(svgElement("path", { d: area, fill: `url(#${this.id})` }));
        svg.append(svgElement("path", { d: path, fill: "none", stroke: color, "stroke-width": 2.2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
        if (points.length === 1) svg.append(svgElement("circle", { cx: points[0].x, cy: points[0].y, r: 3, fill: color }));
      }
      if ((zeroTop || zeroBase) && min <= 0 && max >= 0) svg.append(svgElement("line", { x1: left, x2: width - right, y1: y(0), y2: y(0), stroke: "#68788e", "stroke-width": 0.8, "stroke-dasharray": "4 4" }));
      if (comparison) {
        let path = "", connected = false;
        this.rows.forEach((row, index) => {
          if (!finite(row[comparison.key])) { connected = false; return; }
          path += `${connected ? "L" : "M"}${x(index).toFixed(2)},${y(row[comparison.key]).toFixed(2)} `;
          connected = true;
        });
        svg.append(svgElement("path", { d: path, fill: "none", stroke: comparison.color, "stroke-width": 2.2, "stroke-dasharray": "7 5", "stroke-linejoin": "round", "data-series": "ruonia" }));
        if (this.rows.length === 1 && finite(this.rows[0][comparison.key])) svg.append(svgElement("circle", { cx: x(0), cy: y(this.rows[0][comparison.key]), r: 3, fill: comparison.color }));
      }
      this.crosshair = svgElement("line", { y1: top, y2: height - bottom, stroke: "#8192a9", "stroke-dasharray": "3 3", visibility: "hidden" });
      this.dot = svgElement("circle", { r: 3.5, fill: color, stroke: "#ffffff", "stroke-width": 2, visibility: "hidden" });
      svg.append(this.crosshair, this.dot);
      const overlay = svgElement("rect", { x: left, y: top, width: plotWidth, height: plotHeight, fill: "transparent" });
      overlay.addEventListener("pointermove", (event) => {
        const position = event.clientX - svg.getBoundingClientRect().left;
        let low = 0, high = this.validPoints.length - 1;
        while (low < high) { const middle = Math.floor((low + high) / 2); if (this.validPoints[middle].x < position) low = middle + 1; else high = middle; }
        if (low > 0 && Math.abs(this.validPoints[low - 1].x - position) < Math.abs(this.validPoints[low].x - position)) low--;
        this.showPoint(low);
      });
      overlay.addEventListener("pointerleave", () => this.hideTooltip());
      svg.append(overlay);
      this.tooltip = element("div", "chart-tooltip");
      this.tooltip.hidden = true;
      this.container.replaceChildren(svg, this.tooltip);
      const last = this.validPoints[this.validPoints.length - 1];
      this.container.setAttribute("aria-label", `${label}: ${this.validPoints.length} точек. Последнее значение ${format(last.value, unit)} на ${dateLabel(last.row.time)}.${comparison ? ` RUONIA: ${format(last.row[comparison.key], unit)}.` : ""} Стрелки влево и вправо для просмотра точек.`);
      if (this.hoverIndex !== null && this.hoverIndex !== undefined) this.showPoint(Math.min(this.hoverIndex, this.validPoints.length - 1));
    }
    showPoint(index) {
      const point = this.validPoints?.[index];
      if (!point || !this.tooltip) return;
      this.hoverIndex = index;
      this.crosshair.setAttribute("x1", point.x);
      this.crosshair.setAttribute("x2", point.x);
      this.crosshair.setAttribute("visibility", "visible");
      this.dot.setAttribute("cx", point.x);
      this.dot.setAttribute("cy", point.y);
      this.dot.setAttribute("visibility", "visible");
      const time = element("span", "tooltip-time", dateLabel(point.row.time));
      const suffix = this.options.unit === "money" ? " " + state.currency : "";
      const value = element("span", "tooltip-value", this.options.label + ": " + format(point.value, this.options.unit) + suffix);
      this.tooltip.replaceChildren(time, value);
      if (this.options.comparison) {
        const comparison = this.options.comparison;
        this.tooltip.append(element("span", "tooltip-value benchmark-value", comparison.label + ": " + format(point.row[comparison.key], this.options.unit) + suffix));
      }
      this.tooltip.hidden = false;
      const maxLeft = this.container.clientWidth - this.tooltip.offsetWidth - 7;
      this.tooltip.style.left = Math.max(7, Math.min(maxLeft, point.x + 12)) + "px";
      this.tooltip.style.top = Math.max(3, Math.min(this.container.clientHeight - this.tooltip.offsetHeight - 8, point.y - this.tooltip.offsetHeight - 9)) + "px";
    }
    hideTooltip() {
      this.hoverIndex = null;
      if (this.tooltip) this.tooltip.hidden = true;
      this.crosshair?.setAttribute("visibility", "hidden");
      this.dot?.setAttribute("visibility", "hidden");
    }
  }
  const charts = {
    equity: new SeriesChart("equity-chart", { key: "equity", unit: "money", label: "Капитал", color: "#087f5b" }),
    drawdown: new SeriesChart("drawdown-chart", { key: "drawdown", unit: "percent", label: "Просадка", color: "#be123c", zeroTop: true }),
    turnover: new SeriesChart("turnover-chart", { key: "turnover_cash", unit: "money", label: "Оборот", color: "#2563eb", zeroBase: true }),
    extra: new SeriesChart("extra-chart", { key: "", unit: "number", label: "Дополнительный ряд", color: "#7c3aed" }),
  };
  function renderCharts() {
    const data = state.entityData;
    if (!data) return;
    const rows = Array.isArray(data.series) ? data.series : [];
    const equity = state.equityField === "equity";
    const percent = state.equityField === "total_return";
    const ruonia = data.benchmarks?.ruonia;
    const compare = state.showRuonia && ruonia?.available === true;
    $("ruonia-toggle").checked = compare;
    $("ruonia-toggle").disabled = ruonia?.available !== true;
    $("ruonia-legend").hidden = !compare;
    $("ruonia-drawdown-legend").hidden = !compare;
    $("ruonia-result").textContent = "RUONIA · " + format(ruonia?.total_return, "percent");
    $("ruonia-note").replaceChildren(document.createTextNode(ruonia?.available
      ? compare ? ruonia.message + " Доходность альфы и Sharpe остаются исходными. " : "Включите RUONIA, чтобы сравнить результат с рублёвой ставкой денежного рынка. "
      : (ruonia?.message || "Для этого расчёта нет данных RUONIA.")));
    if (ruonia?.available) {
      const source = element("a", "source-link", "Источник: Банк России");
      source.href = "https://www.cbr.ru/hd_base/ruonia/dynamic/";
      source.target = "_blank"; source.rel = "noopener noreferrer";
      $("ruonia-note").append(source);
    }
    $("equity-title").textContent = percent ? "Накопленная доходность" : equity ? "Капитал" : "Накопленный чистый PnL";
    $("equity-legend").textContent = percent ? "Доходность после издержек · %" : equity ? "Капитал после издержек · " + state.currency : "Чистый PnL · " + state.currency;
    $("equity-tab").classList.toggle("active", equity);
    $("equity-tab").setAttribute("aria-pressed", String(equity));
    $("pnl-tab").classList.toggle("active", !equity && !percent);
    $("pnl-tab").setAttribute("aria-pressed", String(!equity && !percent));
    $("return-tab").classList.toggle("active", percent);
    $("return-tab").setAttribute("aria-pressed", String(percent));
    $("series-period").textContent = rows.length ? dateLabel(rows[0].time) + " — " + dateLabel(rows[rows.length - 1].time) : "Ожидаем временной ряд";
    $("points-note").textContent = finite(data.total_points) && data.total_points > rows.length ? `${integerFormat.format(rows.length)} из ${integerFormat.format(data.total_points)} точек · прорежено` : `${integerFormat.format(rows.length)} точек`;
    charts.equity.setData(rows, { key: state.equityField, unit: percent ? "percent" : "money", label: percent ? "Доходность" : equity ? "Капитал" : "Чистый PnL", zeroBase: !equity,
      comparison: compare ? { key: "ruonia_" + state.equityField, label: "RUONIA", color: "#b45309" } : null });
    charts.drawdown.setData(rows, { comparison: compare ? { key: "ruonia_drawdown", label: "RUONIA", color: "#b45309" } : null });
    const hasCash = rows.some((row) => finite(row.turnover_cash));
    $("turnover-unit").textContent = hasCash ? state.currency : "доля капитала";
    $("turnover-subtitle").textContent = hasCash ? "Полный объём покупок и продаж за шаг" : "Полный оборот за шаг / капитал";
    charts.turnover.setData(rows, { key: hasCash ? "turnover_cash" : "turnover", unit: hasCash ? "money" : "percent" });
    const extras = (data.series_definitions || []).filter((definition) => definition && typeof definition.key === "string" && !CORE_SERIES.has(definition.key));
    $("extra-panel").hidden = !extras.length;
    if (extras.length) {
      if (!extras.some((definition) => definition.key === state.extraField)) state.extraField = extras[0].key;
      const options = document.createDocumentFragment();
      for (const definition of extras) { const option = element("option", "", definition.label || definition.key); option.value = definition.key; options.append(option); }
      $("extra-series").replaceChildren(options);
      $("extra-series").value = state.extraField;
      const definition = extras.find((item) => item.key === state.extraField);
      charts.extra.setData(rows, { ...definition, zeroTop: false, zeroBase: false });
    }
  }
  function renderEntity() {
    const entity = state.entityData?.entity;
    const hasRows = Boolean(entity && state.entityData.series?.length);
    $("entity-empty").hidden = hasRows;
    $("entity-content").hidden = !hasRows;
    if (!entity) { $("entity-name").textContent = "Результаты ещё не опубликованы"; return; }
    $("entity-kind").textContent = entity.kind === "pool" ? "ОБЩИЙ ПОРТФЕЛЬ" : "АЛЬФА";
    $("entity-name").textContent = entity.label || entity.id;
    if (!hasRows) return;
    renderCards(entity);
    renderCharts();
  }
  async function readJson(path, signal) {
    const response = await fetch(path, { cache: "no-store", signal, headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error(`Сервер вернул HTTP ${response.status}`);
    return response.json();
  }
  async function refresh() {
    const generation = ++state.generation;
    state.controller?.abort();
    const controller = new AbortController();
    state.controller = controller;
    state.busy = true;
    const timeout = setTimeout(() => controller.abort("timeout"), 15000);
    $("refresh-button").setAttribute("aria-busy", "true");
    try {
      const payload = await readJson("/api/runs", controller.signal);
      if (generation !== state.generation) return;
      if (!Array.isArray(payload.runs)) throw new Error("Некорректный ответ списка экспериментов");
      state.runs = payload.runs;
      if (!state.runs.some((run) => run.id === state.runId)) {
        state.runId = state.runs[0]?.id || null;
        state.entityId = null;
        state.detail = null;
        state.entityData = null;
      }
      renderRuns();
      if (!state.runId) {
        $("workspace").hidden = true;
        $("empty-state").hidden = false;
        renderEntities();
        document.title = "Alpha View — результаты экспериментов";
        updateUrl();
      } else {
        const detail = await readJson(`/api/runs/${encodeURIComponent(state.runId)}`, controller.signal);
        if (generation !== state.generation) return;
        if (!detail.run || !Array.isArray(detail.entities)) throw new Error("Некорректный ответ эксперимента");
        state.detail = detail;
        if (!detail.entities.some((entity) => entity.id === state.entityId)) {
          state.entityId = detail.entities.find((entity) => entity.kind === "pool")?.id || detail.entities[0]?.id || null;
          state.entityData = null;
        }
        renderRun();
        updateUrl();
        if (state.entityId) {
          const data = await readJson(`/api/runs/${encodeURIComponent(state.runId)}/entities/${encodeURIComponent(state.entityId)}?max_points=1200`, controller.signal);
          if (generation !== state.generation) return;
          if (!data.entity || !Array.isArray(data.series)) throw new Error("Некорректный ответ временного ряда");
          state.entityData = data;
        }
        renderEntity();
      }
      state.lastSuccess = new Date();
      $("error-banner").hidden = true;
      updateConnection();
    } catch (error) {
      if (generation !== state.generation) return;
      const reason = controller.signal.aborted ? "Сервер не ответил за 15 секунд" : error.message;
      $("error-banner").textContent = "Не удалось обновить данные. " + reason + ". " + (state.lastSuccess ? "На экране сохранены последние полученные результаты." : "Проверьте, что сервис Alpha View запущен.");
      $("error-banner").hidden = false;
      $("connection-status").textContent = "Нет обновлений";
      $("connection-status").className = "connection-status error";
    } finally {
      clearTimeout(timeout);
      if (generation === state.generation) {
        state.busy = false;
        $("refresh-button").removeAttribute("aria-busy");
      }
    }
  }
  function updateConnection() {
    $("connection-status").textContent = state.paused ? "Обновление на паузе" : "Автообновление · 5 сек";
    $("connection-status").className = "connection-status" + (state.paused ? "" : " connected");
    $("updated-footer").textContent = state.lastSuccess ? "Получено в " + clockFormat.format(state.lastSuccess) + (state.paused ? " · обновление на паузе" : " · обновление каждые 5 сек") : "Обновление каждые 5 секунд";
  }
  $("refresh-button").addEventListener("click", refresh);
  $("pause-button").addEventListener("click", () => {
    state.paused = !state.paused;
    $("pause-button").setAttribute("aria-pressed", String(state.paused));
    $("pause-button").textContent = state.paused ? "Продолжить" : "Пауза";
    $("pause-button").title = state.paused ? "Возобновить обновление экрана" : "Приостановить обновление экрана";
    if ($("error-banner").hidden) updateConnection();
    if (!state.paused) refresh();
  });
  $("equity-tab").addEventListener("click", () => { state.equityField = "equity"; renderCharts(); });
  $("pnl-tab").addEventListener("click", () => { state.equityField = "pnl"; renderCharts(); });
  $("return-tab").addEventListener("click", () => { state.equityField = "total_return"; renderCharts(); });
  $("ruonia-toggle").addEventListener("change", (event) => {
    state.showRuonia = event.target.checked;
    try { localStorage.setItem("alpha-view-ruonia", String(state.showRuonia)); } catch (_) { /* Storage is optional. */ }
    renderCharts();
  });
  $("extra-series").addEventListener("change", (event) => { state.extraField = event.target.value; renderCharts(); });
  document.addEventListener("visibilitychange", () => { if (!document.hidden && !state.paused && !state.busy) refresh(); });
  window.addEventListener("popstate", () => {
    const query = new URLSearchParams(location.search);
    state.runId = query.get("run"); state.entityId = query.get("entity");
    state.entityData = null; state.detail = null;
    $("entity-content").hidden = true;
    refresh();
  });
  setInterval(() => { if (!state.paused && !state.busy && !document.hidden) refresh(); }, 5000);
  refresh();
})();
