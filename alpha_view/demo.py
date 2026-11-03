"""Deterministic, synthetic example engine for the Alpha View run interface.

This is a small accounting example, not an exchange backtester. Signals observed
at close t become target positions at the start of interval t+1. Every interval
rebalances against *drifted* holdings, commissions are paid from cash, and short
proceeds remain in cash. There is no borrow fee, funding, slippage, holiday
calendar, or final liquidation. Returns and execution prices are synthetic.
"""

from __future__ import annotations

import datetime as dt
import math
import random
import time
from typing import Any, Dict, Iterator, List, Mapping, Sequence


PROTOCOL = "synthetic_close_next_bar_v1"
_DEFAULTS = {
    "bars": 252,
    "delay": 0.05,
    "batch_size": 20,
    "seed": 7,
    "commission_bps": 5.0,
    "initial_capital": 1_000_000.0,
    "synthetic": True,
}
_COMMON_SETTINGS = {"currency", "protocol_id", "periods_per_year", "turnover_convention"}


def _number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError("%s must be a finite number" % name)
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("%s must be a finite number" % name)
    return result


def validate_config(config: Mapping[str, Any]) -> Dict[str, Any]:
    """Reject typos and unbounded demo jobs before creating any output."""
    if not isinstance(config, Mapping):
        raise ValueError("demo config must be an object")
    unknown = set(config) - set(_DEFAULTS) - _COMMON_SETTINGS
    if unknown:
        raise ValueError("Unknown demo settings: %s" % ", ".join(sorted(unknown)))
    result = dict(_DEFAULTS)
    result.update(config)
    for name, lower, upper in (
        ("bars", 2, 10_000),
        ("batch_size", 1, 1_000),
        ("seed", 0, 2**32 - 1),
    ):
        value = _number(result[name], name)
        if not value.is_integer() or not lower <= value <= upper:
            raise ValueError("%s must be an integer in [%s, %s]" % (name, lower, upper))
        result[name] = int(value)
    for name, lower, upper in (
        ("delay", 0.0, 2.0),
        ("commission_bps", 0.0, 1_000.0),
        ("initial_capital", 1.0, 1e15),
    ):
        value = _number(result[name], name)
        if not lower <= value <= upper:
            raise ValueError("%s must be in [%s, %s]" % (name, lower, upper))
        result[name] = value
    if result["synthetic"] is not True:
        raise ValueError("The demo uses synthetic data; synthetic must be true")
    if "periods_per_year" in result and _number(result["periods_per_year"], "periods_per_year") <= 0:
        raise ValueError("periods_per_year must be positive")
    if "currency" in result and (not isinstance(result["currency"], str) or not result["currency"].strip()):
        raise ValueError("currency must be a nonempty string")
    if "turnover_convention" in result and result["turnover_convention"] != "full_traded_notional_over_previous_nav":
        raise ValueError("The demo reports full traded notional / previous NAV")
    if "protocol_id" in result and result["protocol_id"] != PROTOCOL:
        raise ValueError("The demo protocol_id must be %s" % PROTOCOL)
    return result


def _matrix(values: Sequence[Sequence[float]], name: str) -> List[List[float]]:
    result = [[_number(value, name) for value in row] for row in values]
    if not result or not result[0]:
        raise ValueError("%s must be a nonempty rectangular matrix" % name)
    width = len(result[0])
    if any(len(row) != width for row in result):
        raise ValueError("%s must be a rectangular matrix" % name)
    return result


def replay_targets(
    returns: Sequence[Sequence[float]],
    targets: Sequence[Sequence[float]],
    commission_bps: float = 5.0,
) -> Iterator[Dict[str, float]]:
    """Yield a causal replay with full, one-way traded-notional turnover.

    ``targets[t]`` is a decision made after observing ``returns[t]`` and is first
    executed in interval t+1. The first interval is flat. Target dollars equal
    prior NAV times target weights, before fees. ``turnover`` is total absolute
    traded notional / prior NAV (NOT the half-turnover convention); ``cost`` and
    both returns are also fractions of prior NAV. Exposures are opening target
    exposures. The last target is not executed and holdings are not liquidated.
    """
    asset_returns = _matrix(returns, "returns")
    decisions = _matrix(targets, "targets")
    if len(asset_returns) != len(decisions) or len(asset_returns[0]) != len(decisions[0]):
        raise ValueError("returns and targets must have the same shape")
    if any(value <= -1.0 for row in asset_returns for value in row):
        raise ValueError("instrument returns must be greater than -1")
    if any(sum(abs(value) for value in row) > 10.0 for row in decisions):
        raise ValueError("target gross exposure cannot exceed 10")
    fee = _number(commission_bps, "commission_bps") / 10_000.0
    if not 0.0 <= fee <= 0.1:
        raise ValueError("commission_bps must be in [0, 1000]")

    nav = 1.0
    holdings = [0.0] * len(asset_returns[0])
    for index, asset_row in enumerate(asset_returns):
        weights = decisions[index - 1] if index else [0.0] * len(holdings)
        previous_nav = nav
        target_dollars = [weight * previous_nav for weight in weights]
        traded = sum(abs(target - held) for target, held in zip(target_dollars, holdings))
        turnover = traded / previous_nav
        cost = turnover * fee
        gross_return = sum(weight * value for weight, value in zip(weights, asset_row))
        net_return = gross_return - cost
        nav = previous_nav * (1.0 + net_return)
        if not math.isfinite(nav) or nav <= 0.0:
            raise ValueError("Synthetic portfolio NAV became non-positive or non-finite")
        holdings = [target * (1.0 + value) for target, value in zip(target_dollars, asset_row)]
        yield {
            "net_return": net_return,
            "gross_return": gross_return,
            "turnover": turnover,
            "cost": cost,
            "gross_exposure": sum(abs(weight) for weight in weights),
            "net_exposure": sum(weights),
            "names": sum(abs(weight) > 1e-12 for weight in weights),
            "universe_size": len(weights),
            "max_abs_weight": max(map(abs, weights), default=0.0),
        }


def _neutral_weights(values: Sequence[float]) -> List[float]:
    mean = sum(values) / len(values)
    centered = [value - mean for value in values]
    gross = sum(abs(value) for value in centered)
    return [value / gross for value in centered] if gross > 1e-12 else [0.0] * len(values)


def _synthetic_inputs(bars: int, seed: int):
    rng = random.Random(seed)
    returns = []
    strategies = {"momentum": [], "reversion": [], "cycle": []}
    smooth = [0.0] * 4
    for bar in range(bars):
        market = rng.gauss(0.0001, 0.006)
        values = [
            max(-0.12, min(0.12, market + rng.gauss(0.0, 0.011) + 0.001 * math.sin(bar / 35 + i)))
            for i in range(4)
        ]
        returns.append(values)
        smooth = [0.9 * previous + 0.1 * value for previous, value in zip(smooth, values)]
        strategies["momentum"].append(_neutral_weights(smooth))
        strategies["reversion"].append(_neutral_weights([-value for value in values]))
        strategies["cycle"].append(_neutral_weights([math.sin(bar / 35 + i) for i in range(4)]))
    # Pool combines target positions BEFORE replay, trading, costs and metrics.
    strategies["pool"] = [
        [sum(strategies[name][bar][asset] for name in ("momentum", "reversion", "cycle")) / 3.0 for asset in range(4)]
        for bar in range(bars)
    ]
    return returns, strategies


def _dates(bars: int) -> List[str]:
    day = dt.date(2024, 1, 2)
    result = []
    while len(result) < bars:
        if day.weekday() < 5:
            result.append(day.isoformat())
        day += dt.timedelta(days=1)
    return result


def run(writer, config: Mapping[str, Any]) -> None:
    """Run the bundled synthetic example through the public writer SDK."""
    options = validate_config(config)
    writer.check_cancelled()
    returns, strategies = _synthetic_inputs(options["bars"], options["seed"])
    dates = _dates(options["bars"])
    names = {
        "momentum": "Synthetic momentum",
        "reversion": "Synthetic reversion",
        "cycle": "Synthetic cycle",
        "pool": "Synthetic equal-weight pool",
    }
    for entity_id, label in names.items():
        metadata = {
            "synthetic": True,
            "protocol": PROTOCOL,
            "initial_capital": options["initial_capital"],
            "commission_bps": options["commission_bps"],
            "turnover_convention": "full_traded_notional_over_previous_nav",
        }
        if entity_id == "pool":
            metadata["members"] = ["momentum", "reversion", "cycle"]
            metadata["combination"] = "equal_weight_targets_before_costs"
        writer.entity(entity_id, label=label, kind="pool" if entity_id == "pool" else "alpha", metadata=metadata)
    writer.log("SYNTHETIC DEMO: generated prices and signals; no real-market performance. "
               "One-bar causal execution, full-notional turnover, no borrow/funding or final liquidation.")
    writer.progress(0, options["bars"], "Preparing synthetic portfolios")
    engines = {
        name: replay_targets(returns, targets, options["commission_bps"])
        for name, targets in strategies.items()
    }
    pending = {name: [] for name in engines}
    for bar in range(options["bars"]):
        writer.check_cancelled()
        for name, engine in engines.items():
            row = next(engine)
            row["time"] = dates[bar]
            pending[name].append(row)
        if (bar + 1) % options["batch_size"] == 0 or bar + 1 == options["bars"]:
            for name, rows in pending.items():
                writer.check_cancelled()
                writer.append(name, rows)
                rows.clear()
            writer.progress(bar + 1, options["bars"], "Synthetic portfolios: %s / %s bars" % (bar + 1, options["bars"]))
            if bar + 1 < options["bars"] and options["delay"]:
                time.sleep(options["delay"])
    writer.log("Synthetic replay finished; each alpha and the combined portfolio were accounted separately.")
