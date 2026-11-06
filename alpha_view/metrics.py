"""Dependency-free portfolio metrics for the Alpha View interchange format.

``net_return`` is a fraction of NAV immediately before a bar. ``turnover`` is
the FULL bought plus sold notional divided by the same NAV, never half-turnover.
PnL / turnover is cumulative cash PnL divided by cumulative traded cash volume.
The initial capital is included in the high-water mark used for drawdowns.
"""

from datetime import datetime, timezone
import math
from numbers import Real
import re
import statistics
from typing import Callable, Dict, Iterable, List, Mapping


_SPECS = [
    {"key": "pnl", "label": "PnL", "unit": "money"},
    {"key": "equity", "label": "Капитал", "unit": "money"},
    {"key": "total_return", "label": "Доходность", "unit": "percent"},
    {"key": "pnl_per_turnover_bps", "label": "PnL / оборот", "unit": "bps"},
    {"key": "turnover_total", "label": "Оборот: покупки + продажи", "unit": "money"},
    {"key": "max_drawdown", "label": "Максимальная просадка", "unit": "percent"},
    {"key": "sharpe", "label": "Sharpe", "unit": "number"},
    {"key": "calmar", "label": "Кальмар", "unit": "number",
     "description": "CAGR / модуль максимальной просадки за тот же период; без просадки не определён."},
    {"key": "cagr", "label": "CAGR", "unit": "percent"},
    {"key": "n_bars", "label": "Наблюдения", "unit": "integer"},
    {"key": "holdings_mean", "label": "Бумаг в среднем", "unit": "number",
     "description": "Среднее число удерживаемых бумаг по всем барам периода, включая дни без позиций."},
    {"key": "universe_max", "label": "Юниверс, макс.", "unit": "integer",
     "description": "Максимальное число доступных для отбора бумаг за один бар периода."},
    {"key": "max_abs_weight_mean", "label": "Макс. вес акции, средний", "unit": "percent",
     "description": "Среднее по всем барам от максимального абсолютного веса акции относительно капитала; дни без позиций включены."},
]
_CUSTOM = {}  # type: Dict[str, tuple]
_UNITS = {"percent", "number", "money", "bps", "integer"}


def _number(value, name):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError("{} must be a finite number".format(name))
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("{} must be a finite number".format(name))
    return result


def _positive(value, name):
    value = _number(value, name)
    if value <= 0:
        raise ValueError("{} must be positive".format(name))
    return value


def _timestamp(value):
    if not isinstance(value, str) or not value:
        raise ValueError("time must be an ISO date or datetime string")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError as exc:
        raise ValueError("time must be an ISO date or datetime string: {!r}".format(value)) from exc
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


def enrich_series(rows, initial_capital=1.0):
    # type: (Iterable[Mapping], float) -> List[dict]
    """Validate ordered rows and return independent rows with cash-valued curves.

    Optional scalar columns are retained; missing optional values may be None.
    Returns at or below -100% are unsupported, because subsequent NAV-normalized
    returns and turnover would no longer have defined positive denominators.
    """
    initial_capital = _positive(initial_capital, "initial_capital")
    equity = peak = initial_capital
    total_turnover = 0.0
    previous_time = None
    output = []
    for index, original in enumerate(rows):
        if not isinstance(original, Mapping):
            raise ValueError("row {} must be an object".format(index))
        row = dict(original)
        current_time = _timestamp(row.get("time"))
        if previous_time is not None and current_time <= previous_time:
            raise ValueError("row {} time must be strictly increasing".format(index))
        previous_time = current_time
        for key, value in row.items():
            if not isinstance(key, str):
                raise ValueError("row {} column names must be strings".format(index))
            if key == "time" or value is None or isinstance(value, bool):
                continue
            row[key] = _number(value, "row {} {}".format(index, key))
        for key in ("names", "universe_size"):
            if row.get(key) is not None:
                count = _number(row[key], "row {} {}".format(index, key))
                if count < 0 or not count.is_integer():
                    raise ValueError("{} must be a nonnegative integer count".format(key))
        if row.get("max_abs_weight") is not None:
            weight = _number(row["max_abs_weight"], "row {} max_abs_weight".format(index))
            if weight < 0:
                raise ValueError("max_abs_weight must be nonnegative")
        net_return = _number(row.get("net_return"), "row {} net_return".format(index))
        turnover = _number(row.get("turnover"), "row {} turnover".format(index))
        if net_return <= -1:
            raise ValueError("row {} net_return must be greater than -1".format(index))
        if turnover < 0:
            raise ValueError("row {} turnover cannot be negative".format(index))
        turnover_cash = equity * turnover
        equity *= 1.0 + net_return
        total_turnover += turnover_cash
        if not all(math.isfinite(v) for v in (equity, turnover_cash, total_turnover)) or equity <= 0:
            raise ValueError("row {} exceeds supported positive finite NAV/volume".format(index))
        peak = max(peak, equity)
        pnl = equity - initial_capital
        efficiency = pnl / total_turnover * 10000 if total_turnover else None
        if efficiency is not None and not math.isfinite(efficiency):
            efficiency = None
        row.update(
            equity=equity,
            pnl=pnl,
            drawdown=equity / peak - 1.0,
            turnover_cash=turnover_cash,
            traded_volume=turnover_cash,
            cumulative_turnover=total_turnover,
            pnl_per_turnover_bps=efficiency,
        )
        output.append(row)
    return output


def register_metric(key, label, unit, calculator):
    # type: (str, str, str, Callable) -> None
    """Register a metric calculator(enriched_rows, context) -> number or None.

    Context contains initial_capital, periods_per_year and built-in metrics.
    Register plugins when the dashboard process starts. Duplicate keys are an
    error so that a plugin cannot silently change a built-in metric's meaning.
    """
    if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", key):
        raise ValueError("metric key must contain lowercase letters, digits and underscores")
    if key in _CUSTOM or any(spec["key"] == key for spec in _SPECS):
        raise ValueError("metric already registered: {}".format(key))
    if not isinstance(label, str) or not label.strip():
        raise ValueError("metric label must be nonempty")
    if unit not in _UNITS:
        raise ValueError("unknown metric unit: {}".format(unit))
    if not callable(calculator):
        raise ValueError("metric calculator must be callable")
    _CUSTOM[key] = ({"key": key, "label": label, "unit": unit}, calculator)


def metric_specs():
    # type: () -> List[dict]
    """Return JSON-friendly descriptors for automatically rendered metric cards."""
    return [dict(spec) for spec in _SPECS] + [dict(spec) for spec, _ in _CUSTOM.values()]


def calmar_ratio(cagr, max_drawdown):
    """Annualized growth / absolute drawdown over the same observation window."""
    if cagr is None or max_drawdown is None or max_drawdown >= 0:
        return None
    value = cagr / abs(max_drawdown)
    return value if math.isfinite(value) else None


def summarize(rows, initial_capital=1.0, periods_per_year=252):
    # type: (Iterable[Mapping], float, float) -> dict
    """Summarize one entity/scenario/period; never mix independent experiments.

    Sharpe uses arithmetic mean, sample deviation (ddof=1), zero risk-free rate
    and sqrt(periods_per_year). CAGR uses observed bars / periods_per_year.
    Undefined ratios and annualizations outside float range are represented by
    None, never JSON NaN or infinity. Max drawdown is a nonpositive fraction.
    """
    initial_capital = _positive(initial_capital, "initial_capital")
    periods_per_year = _positive(periods_per_year, "periods_per_year")
    enriched = enrich_series(rows, initial_capital)
    returns = [row["net_return"] for row in enriched]
    n_bars = len(enriched)
    last = enriched[-1] if enriched else {}
    equity = last.get("equity", initial_capital)
    cagr = sharpe = None
    if n_bars:
        try:
            cagr = math.expm1((math.log(equity) - math.log(initial_capital)) * periods_per_year / n_bars)
        except OverflowError:
            pass
    if n_bars >= 2:
        deviation = statistics.stdev(returns)
        if deviation:
            sharpe = statistics.mean(returns) / deviation * math.sqrt(periods_per_year)
            if not math.isfinite(sharpe):
                sharpe = None
    total_return = equity / initial_capital - 1.0
    if not math.isfinite(total_return):
        raise ValueError("total return exceeds the supported finite numeric range")
    metrics = dict(
        pnl=equity - initial_capital,
        equity=equity,
        total_return=total_return,
        pnl_per_turnover_bps=last.get("pnl_per_turnover_bps"),
        turnover_total=last.get("cumulative_turnover", 0.0),
        max_drawdown=min((row["drawdown"] for row in enriched), default=0.0),
        sharpe=sharpe,
        cagr=cagr,
        n_bars=n_bars,
        holdings_mean=(statistics.mean(row["names"] for row in enriched)
                       if enriched and all(row.get("names") is not None for row in enriched) else None),
        universe_max=(max(row["universe_size"] for row in enriched)
                      if enriched and all(row.get("universe_size") is not None for row in enriched) else None),
        max_abs_weight_mean=(statistics.mean(row["max_abs_weight"] for row in enriched)
                             if enriched and all(row.get("max_abs_weight") is not None for row in enriched) else None),
    )
    metrics['calmar'] = calmar_ratio(cagr, metrics['max_drawdown'])
    for key, (_, calculator) in _CUSTOM.items():
        context = {"initial_capital": initial_capital, "periods_per_year": periods_per_year,
                   "metrics": dict(metrics)}
        value = calculator([dict(row) for row in enriched], context)
        metrics[key] = None if value is None else _number(value, "metric {}".format(key))
    return metrics
