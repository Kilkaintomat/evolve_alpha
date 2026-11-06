"use strict";

// Exact window accounting from unthinned daily observations. The trading path
// is never rerun when the user changes dates: positions cross window boundaries.
window.AlphaViewAnalysis = {
  window(rows, capital, annual, from = "", to = "") {
    const selected = rows.filter(r => (!from || r.time.slice(0, 10) >= from) && (!to || r.time.slice(0, 10) <= to));
    let equity = capital, peak = capital, volume = 0, drawdown = 0, mean = 0, m2 = 0, count = 0;
    const benchmarkStart = selected[0]?.ruonia_equity;
    let benchmarkPeak = capital;
    const series = selected.map(original => {
      const row = { ...original }, turnover = equity * row.turnover;
      equity *= 1 + row.net_return; volume += turnover; peak = Math.max(peak, equity);
      count++; const delta = row.net_return - mean; mean += delta / count; m2 += delta * (row.net_return - mean);
      Object.assign(row, { equity, pnl: equity - capital, total_return: equity / capital - 1,
        drawdown: equity / peak - 1, turnover_cash: turnover, traded_volume: turnover,
        cumulative_turnover: volume, pnl_per_turnover_bps: volume ? (equity - capital) / volume * 10000 : null });
      drawdown = Math.min(drawdown, row.drawdown);
      if (benchmarkStart > 0 && Number.isFinite(row.ruonia_equity)) {
        row.ruonia_equity = capital * row.ruonia_equity / benchmarkStart;
        benchmarkPeak = Math.max(benchmarkPeak, row.ruonia_equity);
        row.ruonia_pnl = row.ruonia_equity - capital;
        row.ruonia_total_return = row.ruonia_equity / capital - 1;
        row.ruonia_drawdown = row.ruonia_equity / benchmarkPeak - 1;
      }
      return row;
    });
    const optional = (key, max = false) => !count || !selected.every(r => Number.isFinite(r[key])) ? null
      : max ? Math.max(...selected.map(r => r[key])) : selected.reduce((n, r) => n + r[key], 0) / count;
    const cagr = count ? Math.expm1(Math.log(equity / capital) * annual / count) : null;
    const calmar = cagr !== null && drawdown < 0 ? cagr / Math.abs(drawdown) : null;
    return { series, metrics: { equity, pnl: equity - capital, total_return: equity / capital - 1,
      turnover_total: volume, pnl_per_turnover_bps: volume ? (equity - capital) / volume * 10000 : null,
      max_drawdown: drawdown, n_bars: count, cagr: Number.isFinite(cagr) ? cagr : null,
      calmar: Number.isFinite(calmar) ? calmar : null,
      sharpe: count > 1 && m2 > 0 ? mean / Math.sqrt(m2 / (count - 1)) * Math.sqrt(annual) : null,
      holdings_mean: optional('names'), universe_max: optional('universe_size', true), max_abs_weight_mean: optional('max_abs_weight') } };
  },
  holdings(data, from = "", to = "") {
    if (!data?.available) return { available: false, rows: [], days: 0 };
    let days = 0, growth = 1, cashContribution = 0;
    const totals = data.tickers.map(ticker => ({ ticker, held: 0, long: 0, short: 0, abs: 0, net: 0, trades: 0, contribution: 0 }));
    data.dates.forEach((date, day) => {
      if ((from && date < from) || (to && date > to)) return;
      days++;
      for (const [i, w, contribution = 0, traded = false] of data.weights[day]) {
        const t = totals[i];
        if (Math.abs(w) > 1e-12) t.held++;
        if (w > 1e-12) t.long++; if (w < -1e-12) t.short++;
        t.abs += Math.abs(w); t.net += w;
        t.trades += Number(traded); t.contribution += contribution * growth;
      }
      cashContribution += (data.cash_returns?.[day] || 0) * growth;
      growth *= 1 + (data.net_returns?.[day] || 0);
    });
    return { available: true, days, cashContribution, attribution: data.attribution_available, liquidity: data.liquidity,
      rows: totals.filter(t => t.held || t.trades || t.contribution).map(t => ({ ticker: t.ticker,
      frequency: t.held / days, long: t.long / days, short: t.short / days, abs: t.abs / days, net: t.net / days,
      tradingFrequency: data.attribution_available ? t.trades / days : null,
      contribution: data.attribution_available ? t.contribution : null, liquidity: data.liquidity?.tickers[t.ticker] }))
      .sort((a, b) => b.abs - a.abs || a.ticker.localeCompare(b.ticker)) };
  },
  correlations(items, from = '', to = '') {
    // Correlate daily cash PnL, never cumulative PnL levels. Each complete
    // trading path retains its historical NAV before applying the date window.
    const maps = items.map(item => {
      let nav = item.capital;
      const daily = new Map();
      for (const row of item.series) {
        const day = row.time.slice(0, 10), pnl = nav * row.net_return;
        nav *= 1 + row.net_return;
        if ((!from || day >= from) && (!to || day <= to) && Number.isFinite(pnl)) daily.set(day, pnl);
      }
      return daily;
    });
    const dates = maps.length ? [...maps[0].keys()].filter(day => maps.every(m => m.has(day))).sort() : [];
    const vectors = maps.map(m => dates.map(day => m.get(day)));
    const centered = vectors.map(values => {
      const mean = values.reduce((a, b) => a + b, 0) / values.length;
      return values.map(v => v - mean);
    });
    const norms = centered.map(v => Math.sqrt(v.reduce((s, x) => s + x * x, 0)));
    const matrix = centered.map((a, i) => centered.map((b, j) => {
      if (dates.length < 2 || !(norms[i] > 0) || !(norms[j] > 0)) return null;
      const value = a.reduce((s, x, k) => s + (x / norms[i]) * (b[k] / norms[j]), 0);
      return Math.max(-1, Math.min(1, value));
    }));
    return { dates, matrix, daily: vectors };
  },
};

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
    from: "", to: "", universe: 90, scenario: "hard", capital: 1000000, selected: new Set(), draftSelected: new Set(), explorerRun: null,
    raw: new Map(), rawEntityData: null, comparisonMetrics: new Map(), dateRun: null,
    holdingsLoading: new Set(), capacityStudy: [], studyGeneration: 0,
    researchKey: null, researchGeneration: 0, researchBusy: false, researchCharts: [],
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
    { key: "calmar", label: "Кальмар", unit: "number" },
    { key: "max_drawdown", label: "Макс. просадка", unit: "percent" },
    { key: "pnl_per_turnover_bps", label: "PnL / оборот", unit: "bps" },
    { key: "turnover_total", label: "Полный оборот", unit: "money" },
    { key: "cagr", label: "CAGR", unit: "percent" },
    { key: "n_bars", label: "Шагов", unit: "integer" },
  ];
  const CARD_KEYS = ["total_return", "sharpe", "calmar", "max_drawdown", "pnl_per_turnover_bps", "turnover_total"];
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
    clearResearch();
    clearCapacityStudy();
    state.runId = id;
    state.entityId = null;
    state.detail = null;
    state.entityData = null;
    state.extraField = null;
    state.raw.clear(); state.comparisonMetrics.clear(); state.rawEntityData = null;
    $("entity-content").hidden = true;
    $("workspace").hidden = true;
    updateUrl();
    renderRuns();
    refresh();
  }
  function selectEntity(id) {
    if (id === state.entityId) return;
    clearCapacityStudy();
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
    let entities = [...(state.detail?.entities || [])];
    if (state.detail?.run.config.explorer) {
      const custom = state.scenario.startsWith('cost');
      entities = entities.filter(e => e.metadata?.universe_limit === state.universe && e.metadata?.scenario === (custom ? 'hard' : state.scenario) && e.kind === 'alpha');
      if (custom || state.capital !== state.detail.run.config.initial_capital) entities = entities.map(e => ({ ...e,
        id: capitalId(e.metadata.signal + '.u' + state.universe + '.' + state.scenario, state.capital),
        label: e.label + (custom ? ' · издержки ×' + format(scenarioMultiplier(state.scenario)) : ''),
        metadata: { ...e.metadata, scenario: state.scenario, initial_capital: state.capital }, metrics: {} }));
      if (state.selected.size) {
        const id = selectedPoolId();
        const pool = state.detail.entities.find(e => e.id === id) || state.raw.get(id)?.entity || {
          id, label: 'Пул · ' + [...state.selected].sort().join(' + '), kind: 'pool', metrics: {},
          metadata: { signals: [...state.selected], universe_limit: state.universe, scenario: state.scenario } };
        entities.push(pool);
      }
    }
    return entities.map(e => ({ ...e, metrics: state.comparisonMetrics.get(e.id) || (state.from || state.to ? {} : e.metrics) }))
      .sort((a, b) => (b.kind === "pool") - (a.kind === "pool"));
  }
  function capitalId(id, capital) {
    const base = id.replace(/\.c\d+$/, '');
    return base + (capital === state.detail.run.config.initial_capital ? '' : '.c' + capital);
  }
  function selectedPoolId() { return capitalId(['pool', 'u' + state.universe, state.scenario, ...[...state.selected].sort()].join('.'), state.capital); }
  const universeValue = value => value === 'original' ? value : Number(value);
  const universeLabel = value => value === 'original' ? 'Исходный универсум альфы' : 'Топ-' + value;
  const scenarioMultiplier = value => value === 'hard' ? 1 : value === 'stress2x' ? 2 : /^cost(0|[1-9]\d{0,3})$/.test(value) ? Number(value.slice(4)) / 100 : NaN;
  function scenarioForMultiplier(value) {
    if (!Number.isFinite(value) || value < 0 || value > 10 || Math.abs(value * 100 - Math.round(value * 100)) > 1e-8) return null;
    return value === 1 ? 'hard' : value === 2 ? 'stress2x' : 'cost' + Math.round(value * 100);
  }
  const supportsScenario = (config, scenario) => config.explorer.scenarios.includes(scenario)
    || (config.explorer.capacity && scenario !== null && scenarioForMultiplier(scenarioMultiplier(scenario)) === scenario);
  const draftScenario = () => $('scenario-select').value === 'custom'
    ? scenarioForMultiplier($('cost-multiplier').value === '' ? NaN : Number($('cost-multiplier').value)) : $('scenario-select').value;
  function setCostInputs() {
    $('scenario-select').value = state.scenario.startsWith('cost') ? 'custom' : state.scenario;
    $('cost-multiplier').value = scenarioMultiplier(state.scenario);
  }
  function entityLabel(entity) {
    const meta = entity.metadata;
    if (entity.kind === 'pool' && meta?.signals?.length > 5) return `Пул · ${meta.signals.length} альф · ${meta.universe_limit === 'original' ? 'исходный универсум' : 'топ-' + meta.universe_limit}${meta.scenario !== 'hard' ? ' · издержки ×' + format(scenarioMultiplier(meta.scenario)) : ''}`;
    return entity.label || entity.id;
  }
  function controlError(message = '') { $('controls-error').textContent = message; $('controls-error').hidden = !message; }
  function periodBounds() {
    const config = state.detail?.run.config || {};
    return [config.start || config.start_date || config.period_bounds?.[0] || '',
      config.end || config.end_date || config.period_bounds?.[1] || ''];
  }
  function renderPeriodControls() {
    const [start, end] = periodBounds(), custom = $('period-preset').value === 'custom';
    $('custom-date-controls').hidden = !custom;
    const from = state.from || start, to = state.to || end;
    $('active-period').textContent = `Показан период: ${dateLabel(from)} — ${dateLabel(to)}`;
    const changed = ($('date-from').value || start) !== from || ($('date-to').value || end) !== to;
    $('date-edit-note').textContent = changed
      ? 'Даты изменены. Нажмите «Показать период» или Enter, чтобы обновить графики.'
      : 'Укажите даты и нажмите «Показать период» или Enter.';
  }
  function resetSettings() {
    $('cadence-select').value = state.detail.run.config.cadence;
    $('universe-select').value = state.universe; setCostInputs();
    $('capital-input').value = state.capital;
    renderSettings();
  }
  function renderSettings() {
    const config = state.detail.run.config, costs = config.execution || {};
    const monthly = config.cadence === 'monthly', multiplier = scenarioMultiplier(state.scenario);
    const badges = [monthly ? 'Раз в месяц' : 'Раз в неделю', universeLabel(state.universe),
      'Торговые издержки ×' + format(multiplier), format(state.capital, 'money', true) + ' ₽'];
    $('fixed-parameters').replaceChildren(...badges.map(label => element('span', 'parameter-badge', label)));
    $('fixed-method').textContent = `Первая сессия ${monthly ? 'месяца' : 'ISO-недели'} · сигнал с предыдущего закрытия.`;
    $('fixed-costs').textContent = `Комиссия ${format(costs.commission_bps * multiplier)} б.п. · спред и влияние на цену ×${format(multiplier)} · заём акций ${format(costs.borrow_rate, 'percent')} годовых.`;
    $('cost-multiplier-control').hidden = !config.explorer?.capacity;
    const pending = $('cadence-select').value !== config.cadence || universeValue($('universe-select').value) !== state.universe || draftScenario() !== state.scenario || Number($('capital-input').value) !== state.capital;
    $('apply-method').disabled = $('reset-method').disabled = !pending;
    $('method-controls').classList.toggle('pending', pending);
    $('settings-note').classList.toggle('pending', pending);
    $('settings-note').textContent = pending
      ? 'Есть неприменённые изменения. Графики используют параметры на плашках.'
      : 'Параметры зафиксированы.';
    $('original-universe-note').hidden = state.universe !== 'original';
    $('advanced-settings').hidden = !config.explorer?.capacity;
  }
  function configureControls() {
    const config = state.detail.run.config, explorer = config.explorer;
    if (state.dateRun !== state.runId) {
      state.dateRun = state.runId;
      state.from = ''; state.to = '';
      const start = config.start || config.start_date || config.period_bounds?.[0], end = config.end || config.end_date || config.period_bounds?.[1];
      $('date-from').value = start || ''; $('date-to').value = end || '';
      $('date-from').min = $('date-to').min = start || '';
      $('date-from').max = $('date-to').max = end || '';
      const options = [new Option('Вся история', 'all'), new Option('Свои даты', 'custom')];
      if (start && end) for (let year = Number(end.slice(0, 4)); year >= Number(start.slice(0, 4)); year--) options.push(new Option(String(year), String(year)));
      $('period-preset').replaceChildren(...options); $('period-preset').value = 'all';
    }
    renderPeriodControls();
    $('method-controls').hidden = $('pool-controls').hidden = !explorer;
    if (!explorer) { clearResearch(); return; }
    if (state.explorerRun !== state.runId) {
      state.explorerRun = state.runId;
      state.selected = new Set(explorer.signals); state.universe = explorer.universes[0]; state.scenario = explorer.scenarios[0]; state.capital = config.initial_capital;
      $('universe-select').replaceChildren(...explorer.universes.map(u => new Option(universeLabel(u), u)));
      $('scenario-select').replaceChildren(new Option('Базовые торговые ×1', 'hard'), new Option('Стресс: торговые ×2', 'stress2x'),
        ...(explorer.capacity ? [new Option('Свой множитель', 'custom')] : []));
      // Entity links preserve the applied universe/costs and selected pool on reload.
      const baseId = (state.entityId || '').replace(/\.c\d+$/, '');
      const capMatch = (state.entityId || '').match(/\.c(\d+)$/);
      if (capMatch && explorer.capacity) state.capital = Number(capMatch[1]);
      const meta = state.detail.entities.find(e => e.id === baseId)?.metadata;
      const parts = baseId.split('.'), pool = parts[0] === 'pool';
      const universe = meta?.universe_limit ?? universeValue(parts[1]?.slice(1));
      const scenario = meta?.scenario ?? parts[2];
      if (explorer.universes.includes(universe) && supportsScenario(config, scenario)) {
        state.universe = universe; state.scenario = scenario;
        const signals = pool ? meta?.signals || parts.slice(3) : explorer.signals;
        if (signals.length && signals.every(s => explorer.signals.includes(s))) state.selected = new Set(signals);
      }
      if (state.methodView?.runId === state.runId) {
        const saved = state.methodView;
        state.selected = new Set(saved.selected); state.universe = saved.universe; state.scenario = saved.scenario;
        state.capital = saved.capital;
        state.from = saved.from; state.to = saved.to;
        $('date-from').value = state.from || config.start; $('date-to').value = state.to || config.end;
        $('period-preset').value = saved.periodPreset;
        state.entityId = saved.focusSignal ? capitalId(saved.focusSignal + '.u' + state.universe + '.' + state.scenario, state.capital)
          : state.selected.size ? selectedPoolId() : null;
        state.methodView = null;
      }
      $('cadence-select').value = config.cadence;
      state.draftSelected = new Set(state.selected);
      $('universe-select').value = state.universe; setCostInputs();
      $('capital-input').value = state.capital;
      controlError(); renderPeriodControls();
    }
    renderSettings();
    renderPoolSelection();
  }
  function renderPoolSelection() {
    const draft = state.draftSelected;
    const changed = draft.size !== state.selected.size || [...draft].some(s => !state.selected.has(s));
    $('show-selected-pool').disabled = !draft.size;
    $('pool-selection-note').textContent = draft.size ? `Выбрано ${draft.size} из ${state.detail.run.config.explorer.signals.length}${changed ? ' · нажмите «Сложить выбранные»' : ' · равные доли'}` : 'Отметьте альфы в таблице.';
    for (const box of $('comparison-table').querySelectorAll('input[type=checkbox]')) box.checked = draft.has(box.value);
    renderResearchControls();
  }
  function showSelectedPool(focusSignal = null) {
    clearCapacityStudy();
    state.comparisonMetrics.clear(); state.entityData = null; state.rawEntityData = null;
    state.entityId = typeof focusSignal === 'string' && state.detail.run.config.explorer.signals.includes(focusSignal)
      ? capitalId(focusSignal + '.u' + state.universe + '.' + state.scenario, state.capital)
      : state.selected.size ? selectedPoolId() : null;
    $('entity-content').hidden = true;
    updateUrl();
    configureControls(); renderEntities(); renderComparison(); refresh();
  }
  function filteredData(raw) {
    if (!raw || raw.pending) return raw;
    if (!state.from && !state.to) return raw;
    if (raw.sampled) throw new Error('Выбор периода недоступен для прореженного ряда; используйте дневной расчёт полной истории.');
    const config = state.detail.run.config;
    const result = window.AlphaViewAnalysis.window(raw.series, raw.entity.metadata?.initial_capital || config.initial_capital, config.periods_per_year, state.from, state.to);
    const benchmark = raw.benchmarks?.ruonia;
    return { ...raw, series: result.series, total_points: result.series.length, sampled: false,
      entity: { ...raw.entity, metrics: result.metrics },
      benchmarks: { ...raw.benchmarks, ruonia: { ...benchmark, total_return: result.series.at(-1)?.ruonia_total_return ?? null } } };
  }
  function applyPeriod(preset = 'custom') {
    const from = $('date-from').value, to = $('date-to').value;
    if (from && to && from > to) { controlError('Начало периода должно быть не позже конца.'); return; }
    const [start, end] = periodBounds();
    if ([from, to].some(date => date && ((start && date < start) || (end && date > end)))) {
      controlError(`Доступны даты с ${dateLabel(start)} по ${dateLabel(end)}.`); return;
    }
    state.from = from; state.to = to; $('period-preset').value = preset;
    controlError(); renderPeriodControls(); displayPeriod();
  }
  function displayPeriod() {
    renderResearchControls();
    const visible = sortedEntities();
    state.comparisonMetrics.clear();
    if (!state.raw.has(state.entityId) || visible.some(e => !state.raw.has(e.id))) { refresh(); return; }
    try {
      for (const entity of visible) state.comparisonMetrics.set(entity.id, filteredData(state.raw.get(entity.id)).entity.metrics);
      state.rawEntityData = state.raw.get(state.entityId);
      state.entityData = filteredData(state.rawEntityData);
      renderEntity(); renderComparison(); renderCapacityStudy();
    } catch (error) { controlError(error.message); }
  }
  function renderHoldings() {
    if ($('holdings-content').hidden) return;
    if (state.rawEntityData?.holdings?.deferred) { loadHoldings(); return; }
    const result = window.AlphaViewAnalysis.holdings(state.rawEntityData?.holdings, state.from, state.to);
    $('holdings-note').textContent = !result.available ? 'Этот сохранённый расчёт не содержит позиций по акциям.'
      : `${result.days} торговых дней, включая дни без позиций.`;
    if (result.attribution) $('holdings-note').textContent += ` Вклад финансирования денег: ${format(result.cashContribution, 'percent')}.`;
    $('liquidity-note').textContent = result.liquidity ? `Рыночный оборот на ${dateLabel(result.liquidity.asof)}: 2 года с ${dateLabel(result.liquidity.recent_start)}, вся история с ${dateLabel(result.liquidity.start)}. Окна фиксированы.` : '';
    const fragment = document.createDocumentFragment();
    for (const holding of result.rows) {
      const tr = element('tr'); tr.append(element('td', '', holding.ticker));
      for (const key of ['frequency', 'long', 'short', 'abs', 'net']) tr.append(element('td', '', format(holding[key], 'percent')));
      tr.append(element('td', '', format(holding.tradingFrequency, 'percent')));
      tr.append(element('td', holding.contribution > 0 ? 'positive' : holding.contribution < 0 ? 'negative' : '',
        finite(holding.contribution) ? format(holding.contribution * 100) : '—'));
      for (const key of ['two_years', 'all']) {
        const td = element('td', '', format(holding.liquidity?.[key], 'money', true));
        td.title = `${holding.liquidity?.[key === 'all' ? 'all_days' : 'two_year_days'] || 0} дней с известным оборотом`;
        tr.append(td);
      }
      fragment.append(tr);
    }
    $('holdings-table').tBodies[0].replaceChildren(fragment);
  }
  async function loadHoldings() {
    const raw = state.rawEntityData, runId = state.runId, id = state.entityId, key = runId + '/' + id;
    if (!raw || state.holdingsLoading.has(key)) return;
    state.holdingsLoading.add(key); $('holdings-note').textContent = 'Загружаем состав и вклад акций…';
    $('holdings-table').tBodies[0].replaceChildren();
    try {
      const data = await readJson(`/api/runs/${runId}/entities/${id}.holdings`);
      if (data.pending) throw new Error('Расчёт ещё выполняется. Откройте состав после завершения.');
      raw.holdings = data.holdings;
      if (runId === state.runId && id === state.entityId) renderHoldings();
    } catch (error) { if (runId === state.runId && id === state.entityId) $('holdings-note').textContent = 'Не удалось загрузить состав: ' + error.message; }
    finally { state.holdingsLoading.delete(key); }
  }
  function capacityStats(rows) {
    const sum = key => rows.reduce((n, r) => n + (r[key] || 0), 0);
    const max = key => rows.reduce((n, r) => Math.max(n, r[key] || 0), 0);
    const requested = sum('requested_orders'), notional = sum('requested_notional');
    return { requested, above: sum('desired_pov5_count'), fraction: requested ? sum('desired_pov5_count') / requested : null,
      adv: sum('desired_adv5_count'), limited: sum('capacity_limited_orders'), actualAbove: sum('actual_pov5_count'),
      maxPov: max('participation_max'), maxDesired: max('desired_pov_max'),
      fill: notional ? sum('filled_notional') / notional : null, weekends: sum('weekend_trades'),
      unavailable: sum('untradable_orders'), residual: max('unfilled_weight') };
  }
  function renderCapacity() {
    const rows = state.entityData?.series || [];
    const available = state.detail?.run.config.explorer?.capacity && rows.some(r => finite(r.requested_orders));
    $('capacity-panel').hidden = !available;
    if (!available) return;
    const c = capacityStats(rows), fragment = document.createDocumentFragment();
    for (const [label, value] of [
      ['Желаемых заявок > POV 5%', `${c.above} / ${c.requested} (${format(c.fraction, 'percent')})`],
      ['Желаемых заявок > 5% медианы', format(c.adv, 'integer')],
      ['Ограничено ликвидностью', format(c.limited, 'integer')],
      ['Исполнено от заявленного', format(c.fill, 'percent')],
      ['Максимальный желаемый POV', format(c.maxDesired, 'percent')],
      ['Максимальный фактический POV', format(c.maxPov, 'percent')],
      ['Фактических превышений 5%', format(c.actualAbove, 'integer')],
      ['Сделок в выходные', format(c.weekends, 'integer')],
      ['Заявок без доступных котировок/оборота', format(c.unavailable, 'integer')],
      ['Максимальный остаток / NAV', format(c.residual, 'percent')]]) {
      const item = element('div', '', label); item.append(element('strong', '', value)); fragment.append(item);
    }
    $('capacity-summary').replaceChildren(fragment);
    $('capacity-study').disabled = state.studyBusy || !['completed', 'succeeded'].includes(state.detail.run.status);
  }
  function clearCapacityStudy() {
    state.studyGeneration++; state.capacityStudy = []; state.studyBusy = false;
    $('capacity-table').tBodies[0].replaceChildren();
    $('capacity-study-note').textContent = 'Сравните ту же альфу или пул при капиталах от 100 тыс. до 100 млн ₽. Остальные параметры фиксированы.';
  }
  function renderCapacityStudy() {
    const fragment = document.createDocumentFragment();
    for (const raw of state.capacityStudy) {
      const data = filteredData(raw), c = capacityStats(data.series), m = data.entity.metrics;
      const tr = element('tr');
      for (const [value, unit] of [[raw.entity.metadata.initial_capital, 'money'], [m.total_return, 'percent'],
        [c.above, 'integer'], [c.fraction, 'percent'], [c.fill, 'percent'], [c.maxPov, 'percent'],
        [c.actualAbove, 'integer'], [m.max_abs_weight_mean, 'percent']]) tr.append(element('td', '', format(value, unit)));
      fragment.append(tr);
    }
    $('capacity-table').tBodies[0].replaceChildren(fragment);
  }
  async function studyCapacity() {
    clearCapacityStudy(); const generation = state.studyGeneration, run = state.runId, id = state.entityId;
    const capitals = state.detail.run.config.explorer.capacity_capitals;
    state.studyBusy = true; renderCapacity(); $('capacity-panel').querySelector('details').open = true;
    try {
      for (const capital of capitals) {
        if (generation !== state.studyGeneration) return;
        $('capacity-study-note').textContent = `Считаем ${format(capital, 'money', true)} ₽ на всей истории… Готово ${state.capacityStudy.length} из ${capitals.length}.`;
        const endpoint = `/api/runs/${run}/entities/${capitalId(id, capital)}?max_points=10000`;
        const deadline = Date.now() + 180000;
        let raw;
        do {
          raw = await readJson(endpoint);
          if (generation !== state.studyGeneration) return;
          if (raw.pending) await new Promise(resolve => setTimeout(resolve, 750));
        } while (raw.pending && Date.now() < deadline);
        if (raw.pending) throw new Error('Расчёт ещё выполняется. Повторное нажатие использует сохранённые результаты.');
        state.capacityStudy.push(raw); renderCapacityStudy();
      }
      $('capacity-study-note').textContent = 'Готово. Каждый капитал исполнен отдельно; сигналы, календарь и издержки одинаковы. Даты сверху меняют окно сравнения.';
    } catch (error) { if (generation === state.studyGeneration) $('capacity-study-note').textContent = error.message; }
    finally { if (generation === state.studyGeneration) { state.studyBusy = false; renderCapacity(); } }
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
      button.append(icon, element("span", "entity-item-label", entityLabel(entity)));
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
    if (finite(config.initial_capital)) addContext("Начальный капитал", format(config.explorer ? state.capital : config.initial_capital, "money", true) + " " + state.currency);
    if (finite(config.commission_bps)) addContext("Комиссия", format(config.commission_bps, "bps"));
    if (typeof config.protocol_id === "string") addContext("Протокол", config.protocol_id);
    if (typeof config.universe === "string") addContext("Универсум", config.explorer ? universeLabel(state.universe) : config.universe);
    $("run-context").replaceChildren(context);
    $("run-context").hidden = !context.childNodes.length && !$("run-context").childNodes.length;
    renderEntities();
    renderComparison();
  }
  function renderComparison() {
    const entities = sortedEntities();
    const explorer = state.detail?.run.config.explorer;
    const definitions = [...descriptors().values()].filter((definition) =>
      DEFAULT_METRICS.some((item) => item.key === definition.key) || entities.some((item) => finite(item.metrics?.[definition.key])));
    const head = element("tr");
    if (explorer) head.append(element('th', 'selection-cell', 'В пул'));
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
      if (explorer) {
        const cell = element('td', 'selection-cell');
        // Clicking the checkbox must never navigate away from the open chart.
        cell.addEventListener('click', event => event.stopPropagation());
        if (entity.kind === 'alpha') {
          const signal = entity.metadata.signal, box = element('input');
          box.type = 'checkbox'; box.value = signal; box.checked = state.draftSelected.has(signal);
          box.setAttribute('aria-label', 'Включить ' + (explorer.signal_labels?.[signal] || signal) + ' в пул');
          box.addEventListener('change', () => {
            if (box.checked) state.draftSelected.add(signal); else state.draftSelected.delete(signal);
            renderPoolSelection();
          });
          cell.append(box);
        } else cell.textContent = 'Σ';
        row.append(cell);
      }
      const nameCell = element("td");
      const button = element("button", "table-entity", entityLabel(entity));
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
        const cell = element("td", definition.key === 'max_drawdown' && finite(value) ? 'drawdown-value'
          : colored && finite(value) && value !== 0 ? value > 0 ? "positive" : "negative" : "", format(value, definition.unit, true));
        if (finite(value)) cell.title = format(value, definition.unit) + (definition.unit === "money" ? " " + state.currency : "");
        row.append(cell);
      }
      row.addEventListener("click", () => selectEntity(entity.id));
      body.append(row);
    }
    const focusedSignal = $('comparison-table').contains(document.activeElement) && document.activeElement.type === 'checkbox' ? document.activeElement.value : null;
    $("comparison-table").tBodies[0].replaceChildren(body);
    if (focusedSignal) [...$('comparison-table').querySelectorAll('input')].find(box => box.value === focusedSignal)?.focus({ preventScroll: true });
    $("comparison-count").textContent = entities.length;
  }
  function renderCards(entity) {
    const fragment = document.createDocumentFragment();
    const definitions = descriptors();
    const descriptions = {
      total_return: "За выбранный период", sharpe: "С учётом частоты наблюдений",
      calmar: "CAGR / |макс. просадка|",
      max_drawdown: "От максимума капитала", pnl_per_turnover_bps: "Чистый PnL / покупки и продажи",
      turnover_total: "Покупки + продажи · " + state.currency,
    };
    for (const key of CARD_KEYS) {
      const definition = definitions.get(key);
      const value = entity.metrics?.[key];
      const card = element("article", "metric-card");
      const colored = key !== "turnover_total";
      const valueClass = key === 'max_drawdown' && finite(value) ? ' drawdown-value'
        : colored && finite(value) && value !== 0 ? value > 0 ? " positive" : " negative" : "";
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
  function researchKey() {
    return JSON.stringify([state.runId, state.universe, state.scenario, state.capital, state.from, state.to, [...state.draftSelected].sort()]);
  }
  function clearResearch() {
    state.researchGeneration++; state.researchKey = null; state.researchBusy = false;
    state.researchCharts.forEach(chart => chart.observer?.disconnect()); state.researchCharts = [];
    $('research-charts').replaceChildren(); $('research-panel').hidden = true;
    $('correlation-table').tHead.replaceChildren(); $('correlation-table').tBodies[0].replaceChildren();
  }
  function renderResearchControls() {
    if (state.researchKey && state.researchKey !== researchKey()) {
      clearResearch(); $('research-status').textContent = 'Выбор или параметры изменились. Нажмите «Графики и корреляции».';
    }
    $('show-correlations').disabled = state.draftSelected.size < 2 || state.researchBusy;
  }
  async function showCorrelations() {
    clearResearch();
    const generation = state.researchGeneration, key = researchKey();
    state.researchKey = key; state.researchBusy = true; renderResearchControls();
    const config = state.detail.run.config, items = [];
    const signals = [...state.draftSelected].sort();
    try {
      for (const signal of signals) {
        const id = capitalId(signal + '.u' + state.universe + '.' + state.scenario, state.capital);
        const deadline = Date.now() + 180000;
        let raw;
        do {
          if (generation !== state.researchGeneration) return;
          $('research-status').textContent = `Загружаем ${signal}… ${items.length} из ${signals.length}`;
          raw = await fullEntity(id);
          if (raw.pending) await new Promise(resolve => setTimeout(resolve, 750));
        } while (raw.pending && Date.now() < deadline);
        if (generation !== state.researchGeneration) return;
        if (raw.pending) throw new Error('Расчёт продолжается. Нажмите кнопку повторно позже.');
        if (raw.sampled) throw new Error('Для корреляций нужен полный дневной ряд.');
        items.push({ id, label: config.explorer.signal_labels?.[signal] || signal,
          capital: raw.entity.metadata?.initial_capital || config.initial_capital, series: raw.series });
      }
      if (generation !== state.researchGeneration) return;
      const result = window.AlphaViewAnalysis.correlations(items, state.from, state.to);
      const head = element('tr'); head.append(element('th', '', 'Сигнал'));
      items.forEach(item => head.append(element('th', '', item.label)));
      $('correlation-table').tHead.replaceChildren(head);
      result.matrix.forEach((values, i) => {
        const row = element('tr'); row.append(element('th', '', items[i].label));
        values.forEach((value, j) => {
          const cell = element('td', '', format(value));
          cell.title = `${items[i].label} / ${items[j].label}: ${finite(value) ? value.toFixed(6) : 'не определена'} · ${result.dates.length} общих дней`;
          if (finite(value)) cell.style.backgroundColor = `rgba(${value >= 0 ? '37,99,235' : '217,119,6'},${Math.abs(value) * .3})`;
          row.append(cell);
        });
        $('correlation-table').tBodies[0].append(row);
      });
      $('research-context').textContent = `${dateLabel(state.from || periodBounds()[0])} — ${dateLabel(state.to || periodBounds()[1])} · ${config.cadence === 'monthly' ? 'раз в месяц' : 'раз в неделю'} · ${universeLabel(state.universe)} · издержки ×${format(scenarioMultiplier(state.scenario))} · ${format(state.capital, 'money', true)} ₽`;
      $('correlation-note').textContent = `Пирсон · ${result.dates.length} общих дней · −1…+1 · «—» при постоянном PnL или недостатке данных. PnL в ₽ по фактическому капиталу.`;
      $('research-panel').hidden = false;
      items.forEach((item, i) => {
        const card = element('div', 'research-chart-card'); card.append(element('h4', '', item.label));
        const container = element('div', 'chart'); container.id = 'research-chart-' + i;
        container.setAttribute('role', 'img'); card.append(container); $('research-charts').append(card);
        const chart = new SeriesChart(container.id, { key: 'pnl', unit: 'money', label: item.label + ' · PnL', color: '#2563eb', zeroBase: true });
        let cumulative = 0;
        chart.setData(result.dates.map((time, day) => ({ time, pnl: cumulative += result.daily[i][day] })));
        state.researchCharts.push(chart);
      });
      $('research-status').textContent = `Показано ${items.length} сигналов. Матрица рассчитана только для них.`;
      $('research-panel').scrollIntoView({ block: 'start', behavior: 'smooth' });
    } catch (error) {
      if (generation === state.researchGeneration) $('research-status').textContent = 'Не удалось сравнить: ' + error.message;
    } finally {
      if (generation === state.researchGeneration) { state.researchBusy = false; renderResearchControls(); }
    }
  }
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
    $('entity-empty').textContent = state.entityData?.pending ? state.entityData.message
      : state.from || state.to ? 'В выбранном периоде нет наблюдений.' : 'Результаты ещё не опубликованы.';
    if (!entity) { $("entity-name").textContent = "Результаты ещё не опубликованы"; return; }
    $("entity-kind").textContent = entity.kind === "pool" ? "ОБЩИЙ ПОРТФЕЛЬ" : "АЛЬФА";
    $("entity-name").textContent = entityLabel(entity);
    if (!hasRows) return;
    renderCards(entity);
    renderCharts();
    renderHoldings();
    renderCapacity();
  }
  async function readJson(path, signal) {
    const response = await fetch(path, { cache: "no-store", signal, headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error(`Сервер вернул HTTP ${response.status}`);
    const data = await response.json();
    if (data.holdings?.encoding === 'gzip-json') {
      const bytes = Uint8Array.from(atob(data.holdings.data), c => c.charCodeAt(0));
      const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
      data.holdings = await new Response(stream).json();
    }
    return data;
  }
  async function fullEntity(id, signal) {
    const runId = state.runId;
    const meta = state.detail.entities.find(e => e.id === id);
    const cached = state.raw.get(id);
    if (cached && (!meta || cached.entity.revision === meta.revision)) return cached;
    const data = await readJson(`/api/runs/${encodeURIComponent(runId)}/entities/${encodeURIComponent(id)}?max_points=10000`, signal);
    if (state.runId !== runId) return data;
    if (!data.pending && data.entity && Array.isArray(data.series)) {
      state.raw.delete(id); state.raw.set(id, data);
      while (state.raw.size > 16) state.raw.delete(state.raw.keys().next().value);
    }
    return data;
  }
  async function refresh() {
    const generation = ++state.generation;
    state.controller?.abort();
    const controller = new AbortController();
    state.controller = controller;
    state.busy = true;
    const timeout = setTimeout(() => controller.abort("timeout"), 60000);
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
        configureControls();
        const visible = sortedEntities();
        if (!visible.some((entity) => entity.id === state.entityId)) {
          state.entityId = visible.find((entity) => entity.kind === "pool")?.id || visible[0]?.id || null;
          state.entityData = null;
        }
        renderRun();
        updateUrl();
        if (state.entityId) {
          const data = await fullEntity(state.entityId, controller.signal);
          if (generation !== state.generation) return;
          if (!data.entity || !Array.isArray(data.series)) throw new Error("Некорректный ответ временного ряда");
          state.rawEntityData = data;
          state.entityData = filteredData(data);
          if (!data.pending) state.comparisonMetrics.set(state.entityId, state.entityData.entity.metrics);
        }
        renderEntity();
        // Only the active universe/scenario is fetched. Subsequent period edits
        // reuse these exact observations without HTTP or execution work.
        if (detail.run.config.explorer || state.from || state.to) {
          const others = visible.filter(e => e.id !== state.entityId);
          for (const entity of others) {
            const data = await fullEntity(entity.id, controller.signal);
            if (generation !== state.generation) return;
            if (!data.pending) state.comparisonMetrics.set(entity.id, filteredData(data).entity.metrics);
          }
          renderComparison();
        }
      }
      state.lastSuccess = new Date();
      $("error-banner").hidden = true;
      updateConnection();
    } catch (error) {
      if (generation !== state.generation) return;
      const reason = controller.signal.aborted ? "Сервер не ответил за 60 секунд" : error.message;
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
  $('apply-period').addEventListener('click', () => applyPeriod());
  for (const id of ['date-from', 'date-to']) {
    $(id).addEventListener('input', () => { $('period-preset').value = 'custom'; renderPeriodControls(); });
    $(id).addEventListener('keydown', event => { if (event.key === 'Enter') { event.preventDefault(); applyPeriod(); } });
  }
  $('period-preset').addEventListener('change', event => {
    const value = event.target.value, [start, end] = periodBounds();
    if (value === 'custom') {
      controlError(); renderPeriodControls(); $('date-from').focus(); return;
    }
    if (value === 'all') {
      state.from = ''; state.to = '';
      $('date-from').value = start; $('date-to').value = end;
      controlError(); renderPeriodControls(); displayPeriod(); return;
    }
    $('date-from').value = start && start > value + '-01-01' ? start : value + '-01-01';
    $('date-to').value = end && end < value + '-12-31' ? end : value + '-12-31';
    applyPeriod(value);
  });
  $('help-button').addEventListener('click', () => $('help-dialog').showModal());
  $('show-correlations').addEventListener('click', showCorrelations);
  $('hide-correlations').addEventListener('click', () => { clearResearch(); renderResearchControls(); $('research-status').textContent = 'Нажмите «Графики и корреляции», чтобы построить сравнение.'; });
  for (const id of ['cadence-select', 'universe-select']) $(id).addEventListener('change', renderSettings);
  $('scenario-select').addEventListener('change', () => {
    if ($('scenario-select').value !== 'custom') $('cost-multiplier').value = scenarioMultiplier($('scenario-select').value);
    renderSettings();
  });
  $('cost-multiplier').addEventListener('input', () => {
    const scenario = scenarioForMultiplier(Number($('cost-multiplier').value));
    $('scenario-select').value = ['hard', 'stress2x'].includes(scenario) ? scenario : 'custom';
    renderSettings();
  });
  $('capital-input').addEventListener('input', renderSettings);
  $('capacity-study').addEventListener('click', studyCapacity);
  $('reset-method').addEventListener('click', () => { controlError(); resetSettings(); });
  $('show-selected-pool').addEventListener('click', () => { state.selected = new Set(state.draftSelected); showSelectedPool(); });
  $('select-all-alphas').addEventListener('click', () => { state.draftSelected = new Set(state.detail.run.config.explorer.signals); renderPoolSelection(); });
  $('clear-alphas').addEventListener('click', () => { state.draftSelected.clear(); renderPoolSelection(); });
  $('apply-method').addEventListener('click', () => {
    const config = state.detail.run.config, cadence = $('cadence-select').value;
    const focusSignal = state.rawEntityData?.entity.kind === 'alpha' ? state.rawEntityData.entity.metadata?.signal : null;
    const universe = universeValue($('universe-select').value), scenario = draftScenario(), capital = Number($('capital-input').value);
    if (scenario === null) { controlError('Множитель торговых издержек: от 0 до 10, шаг 0,01.'); return; }
    if (!Number.isInteger(capital) || capital < 10000 || capital > 1000000000 || (!config.explorer.capacity && capital !== config.initial_capital)) {
      controlError('Начальный капитал должен быть целым числом от 10 тыс. до 1 млрд ₽.'); return;
    }
    if (!config.explorer.universes.includes(universe) || !supportsScenario(config, scenario)) {
      controlError('Для выбранных параметров нет расчёта.'); return;
    }
    if (cadence === config.cadence) {
      state.universe = universe; state.scenario = scenario; state.capital = capital;
      controlError(); showSelectedPool(focusSignal); return;
    }
    const run = state.runs.find(r => r.config?.explorer?.family === config.explorer.family && r.config.cadence === cadence
      && r.config.source_panel_sha256 === config.source_panel_sha256 && r.config.initial_capital === config.initial_capital
      && ['completed', 'succeeded'].includes(r.status) && r.config.explorer.universes.includes(universe) && supportsScenario(r.config, scenario)
      && JSON.stringify(r.config.execution, Object.keys(r.config.execution).filter(k => !['weekly_only', 'monthly_only'].includes(k)).sort())
        === JSON.stringify(config.execution, Object.keys(config.execution).filter(k => !['weekly_only', 'monthly_only'].includes(k)).sort()));
    if (!run) { controlError('Для этого метода ещё нет результатов. Сначала нужен отдельный расчёт с выбранной частотой.'); return; }
    state.methodView = { runId: run.id, selected: [...state.selected], universe, scenario, capital, focusSignal, from: state.from, to: state.to,
      periodPreset: $('period-preset').value };
    controlError(); selectRun(run.id);
  });
  $('holdings-toggle').addEventListener('click', () => {
    const expanded = $('holdings-content').hidden; $('holdings-content').hidden = !expanded;
    $('holdings-toggle').setAttribute('aria-expanded', String(expanded));
    $('holdings-toggle').textContent = expanded ? 'Скрыть состав' : 'Показать состав'; renderHoldings();
  });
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
    clearResearch();
    clearCapacityStudy(); state.explorerRun = null;
    const query = new URLSearchParams(location.search);
    state.runId = query.get("run"); state.entityId = query.get("entity");
    state.raw.clear(); state.comparisonMetrics.clear(); state.rawEntityData = null;
    state.entityData = null; state.detail = null;
    $("entity-content").hidden = true;
    refresh();
  });
  setInterval(() => { if (!state.paused && !state.busy && !document.hidden) refresh(); }, 5000);
  refresh();
})();
