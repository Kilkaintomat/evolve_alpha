"""Ulcer Index and Martin ratio of one portfolio window, with explicit conventions."""

import math
from collections import defaultdict

from .common import numeric


def window_risk(doc, window):
    metrics = window["metrics"]
    native = window.get("native_metrics") or {}
    if doc.get("metric_sources", {}).get(
        "native"
    ) == "robust/result.json" and isinstance(native, dict):
        ulcer, martin = numeric(native.get("ulcer")), numeric(native.get("martin"))
        if ulcer is not None or martin is not None:
            return dict(
                ulcer_index_pct=100 * ulcer if ulcer is not None else None,
                martin_ratio=martin,
                source="robust/result.json",
                basis="bar_nav",
                benchmark="RUONIA",
                denominator_floor_pct=0.1,
            )
    if any(metrics.get(k) is not None for k in ("ulcer_index_pct", "martin_ratio")):
        return dict(
            ulcer_index_pct=metrics.get("ulcer_index_pct"),
            martin_ratio=metrics.get("martin_ratio"),
            source="windows[].metrics",
            basis="published",
            benchmark=doc.get("benchmark"),
        )
    daily = window.get("daily") or []
    capital = window.get("capital_rub")
    if (
        not daily
        or not capital
        or capital <= 0
        or window.get("sessions") not in (None, len(daily))
    ):
        return {}
    nav = peak = benchmark_nav = capital
    matched = bool(doc.get("benchmark"))
    squares = []
    for row in daily:
        value = numeric(row.get("net_pnl_rub"))
        if value is None or nav + value <= 0:
            return {}
        nav += value
        peak = max(peak, nav)
        squares.append((nav / peak - 1) ** 2)
        bench = numeric(row.get("benchmark_pnl_rub"))
        if bench is None:
            matched = False
        else:
            benchmark_nav += bench
            matched = matched and benchmark_nav > 0
    ulcer = math.sqrt(math.fsum(squares) / len(daily))
    periods = doc.get("calculation", {}).get("daily_annualization", 252)
    martin = None
    if matched and ulcer > 0 and periods > 0:
        try:
            power = periods / len(daily)
            martin = (
                math.expm1(math.log(nav / capital) * power)
                - math.expm1(math.log(benchmark_nav / capital) * power)
            ) / ulcer
        except OverflowError:
            pass
    return dict(
        ulcer_index_pct=100 * ulcer,
        martin_ratio=martin if martin is not None and math.isfinite(martin) else None,
        source="windows[].daily",
        basis="daily_nav",
        benchmark=doc.get("benchmark"),
        sessions_per_year=periods,
        denominator_floor_pct=0,
    )


def checkpoint_metric(key):
    # Explicit units only; e.g. ulcer_pct_cref and recency-weighted Martin are different measures.
    return {
        "ulcer index, % nav": ("ulcer_index_pct", 1),
        "martin ratio": ("martin_ratio", 1),
        "ulcer": ("ulcer_index_pct", 100),
        "martin": ("martin_ratio", 1),
        "ulcer_index_pct": ("ulcer_index_pct", 1),
        "martin_ratio": ("martin_ratio", 1),
    }.get(key.casefold().removeprefix("metric.").removeprefix("risk."))


def checkpoint_history(doc):
    # A row can appear twice when both VAL and OOS were published. Draw IS once.
    history = defaultdict(lambda: defaultdict(dict))
    for row in doc.get("epoch_ratios", []):
        measure = checkpoint_metric(row["metric"])
        if measure is None:
            continue
        key, scale = measure
        for role, value in (
            ("IS", row["inside"]),
            (row["numerator"].upper(), row["outside"]),
        ):
            if value is not None:
                history[key][(row["subject"], role)][row["epoch"]] = value * scale
    return history
