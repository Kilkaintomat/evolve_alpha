"""ТЗ.txt walk-forward driver: 70 mini-train / 30 val / 30 minitest, step 30.

п.4-6 verbatim: the window [mini-train 70 | val 30 | minitest 30] slides in steps of the
minitest size. Before every minitest block the strategy-layer parameters (top-K, rebalance
step) are re-tuned: each candidate combo is simulated FRESH over the trailing
mini-train+val 100 days and scored by the val-block Calmar (п.5: "учимся пока растет
метрика на val, метрика на minitrain нас не интересует"). The winning combo then drives the
CONTINUOUS main book through the minitest month, whose daily rows go to the report
(п.5: "симуляция торговли на minitest идет в отчет... метрики на каждый день"). The next
window starts 30 days later (п.6), so its val block is the month just traded.

The first minitest day is SIM_START (2014-01-01, п.3); the tuning windows before it reach
into 2013, which the ТЗ reserves for training only. Everything after 2024-01-01 (п.2) never
enters unless the caller explicitly passes the holdout span.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from itertools import product

import numpy as np
import pandas as pd

from foundation.scoring import calmar_from_path, sharpe_from_returns
from factor_portfolio.tz_sim import TZData, TZParams, TZPortfolioSim, build_tz_data

MINI_TRAIN = 70
VAL = 30
MINITEST = 30

# Book mode (п.10): "long" = стратегия 'лонги' (default), "long_short" = стратегия 'шорты'
# (top-K long + bottom-K short, dollar-neutral). Set ALPHA_BOOK=long_short at launch.
# Read at call time so a driver (run_stage3 --book) can flip it after import.
_BOOK_ALIASES = {"long_only": "long", "ls": "long_short", "longshort": "long_short"}


def book_side() -> str:
    raw = os.environ.get("ALPHA_BOOK", "long").strip().lower()
    return _BOOK_ALIASES.get(raw, raw)

# Default tuning grid of the strategy layer (the factor body has no free parameters).
# п.14 fixes top-30 as the base case; smaller books are legal (<= 30) and the val block
# picks among them. The rebalance step tunes around the 1% rule of п.9.
DEFAULT_GRID: dict[str, tuple] = {"top_k": (10, 30), "threshold": (0.01,)}
FULL_GRID: dict[str, tuple] = {"top_k": (5, 10, 20, 30), "threshold": (0.005, 0.01, 0.02)}


@dataclass
class WalkForwardResult:
    daily: pd.DataFrame            # minitest-day rows of the continuous book (п.5)
    metrics: dict                  # п.7: calmar (main), sharpe, mdd, pnl
    schedule: pd.DataFrame         # chosen params per window


def _combos(grid: dict[str, tuple]) -> list[TZParams]:
    keys = sorted(grid)
    return [TZParams(side=book_side(), **dict(zip(keys, vals)))
            for vals in product(*(grid[k] for k in keys))]


def _val_score(data: TZData, scores: np.ndarray, p: TZParams,
               i_tune_start: int, i_val_start: int, i_val_stop: int) -> tuple[float, float]:
    """Fresh-book sim over [tune_start, val_stop); score = (val Calmar, val PnL)."""
    sim = TZPortfolioSim(data)
    out = sim.run(i_tune_start, i_val_stop, p, scores)
    val = out.iloc[i_val_start - i_tune_start:]
    path = val["equity"].values
    if len(path) < 5 or path[0] <= 0:
        return (-1e9, -1e9)
    pnl = path[-1] / path[0] - 1.0
    return (float(calmar_from_path(path / path[0])), float(pnl))


def tz_metrics(daily: pd.DataFrame, *, ruonia_daily: pd.Series | None = None) -> dict:
    """п.7 metric card over the concatenated minitest days."""
    eq = daily["equity"]
    ret = daily["ret"].fillna(0.0)
    path = (eq / eq.iloc[0]).values if len(eq) else np.array([1.0])
    peak = np.maximum.accumulate(path)
    mdd = float((1.0 - path / peak).max()) if len(path) else 0.0
    excess = ret - (ruonia_daily.reindex(daily.index).fillna(0.0) if ruonia_daily is not None else 0.0)
    downside = excess[excess < 0]
    sortino = (float(excess.mean() / downside.std(ddof=1) * np.sqrt(252))
               if len(downside) > 2 and float(downside.std(ddof=1)) > 1e-12 else float("nan"))
    return {
        "calmar": float(calmar_from_path(path)),                    # главная метрика (п.7)
        "sharpe": float(sharpe_from_returns(excess.values)),        # sharp по избытку над RUONIA
        "sortino": sortino,
        "max_drawdown": mdd,
        "net_pnl": float(path[-1] - 1.0),
        "cagr": float(path[-1] ** (252.0 / max(len(path), 1)) - 1.0),
        "mean_cash_frac": float(daily["cash_frac"].mean()),
        "mean_n_held": float(daily["n_held"].mean()),
        "fees_total": float(daily["fee"].sum()),
        "days": int(len(daily)),
    }


def run_walkforward(panel: pd.DataFrame, factor_wide: pd.DataFrame, *,
                    sim_start: pd.Timestamp, sim_stop: pd.Timestamp | None = None,
                    grid: dict[str, tuple] | None = None,
                    price_basis: str = "close",
                    mini_train: int = MINI_TRAIN, val: int = VAL, minitest: int = MINITEST,
                    ) -> WalkForwardResult:
    """Full ТЗ protocol over [sim_start, sim_stop] for one score matrix."""
    data = build_tz_data(panel, price_basis=price_basis)
    scores = factor_wide.reindex(index=data.dates, columns=data.names).values
    combos = _combos(grid or DEFAULT_GRID)

    t_end = len(data.dates) if sim_stop is None else int(data.dates.searchsorted(sim_stop, side="right"))
    lookback = mini_train + val
    # If the panel starts later than sim_start allows, begin at the first bar with a full
    # tuning window (production panels carry 2013 history before SIM_START, so this clamp
    # only fires on short synthetic panels).
    t0 = max(int(data.dates.searchsorted(sim_start)), lookback)
    if t_end - t0 < 1:
        raise ValueError(f"no simulatable bars: panel has {len(data.dates)} rows, "
                         f"tuning lookback {lookback}, sim_start {sim_start}")

    main = TZPortfolioSim(data)
    pieces: list[pd.DataFrame] = []
    sched: list[dict] = []
    ruonia = pd.Series(data.ruonia_daily, index=data.dates)

    i = t0
    while i < t_end:
        stop = min(i + minitest, t_end)
        if len(combos) > 1:
            ranked = sorted(
                combos,
                key=lambda p: _val_score(data, scores, p, i - lookback, i - val, i),
                reverse=True,
            )
            best = ranked[0]
        else:
            best = combos[0]
        seg = main.run(i, stop, best, scores)
        pieces.append(seg)
        sched.append({"minitest_start": data.dates[i], "top_k": best.top_k,
                      "threshold": best.threshold})
        i = stop

    daily = pd.concat(pieces)
    daily["ret"] = daily["equity"].pct_change()   # recompute across segment seams
    return WalkForwardResult(daily=daily,
                             metrics=tz_metrics(daily, ruonia_daily=ruonia),
                             schedule=pd.DataFrame(sched))
