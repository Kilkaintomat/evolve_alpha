"""Per-stock metric cards, accuracy tests and partition slices.

stream_metrics mirrors foundation.tz_walkforward.tz_metrics formulas (Sharpe and
Sortino on the raw stream, Calmar via scoring.calmar_from_path, CAGR from the
compound path) so per-stock cards are comparable with the rest of the repo.
net_pnl is the compound path end minus one; pnl_sum is the paper-style
non-compounded sum of daily pnl on unit notional.

No metric here nets out RUONIA (project decision 2026-07-30). The excess-over-cash
convention it replaced measured idle cash on a mostly-flat stream, not the strategy:
a stream that stays out of the market got Sharpe around -3 while its net_pnl was
positive. RUONIA stays a benchmark row in the tables and a line on the charts.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import binomtest

from foundation.scoring import calmar_from_path, sharpe_from_returns
from foundation.splits import TEST_END, TEST_START, VAL_END, VAL_START

SLICES = ("full", "val", "test")


def slice_mask(index: pd.DatetimeIndex, which: str) -> pd.Series:
    if which == "full":
        m = pd.Series(True, index=index)
    elif which == "val":
        m = pd.Series((index >= VAL_START) & (index <= VAL_END), index=index)
    elif which == "test":
        m = pd.Series((index >= TEST_START) & (index <= TEST_END), index=index)
    else:
        raise ValueError(which)
    return m


def stream_metrics(pnl: pd.Series) -> dict:
    """Metric card of a daily pnl stream (return units on unit notional)."""
    pnl = pnl.astype(float).fillna(0.0)
    n = int(len(pnl))
    if n == 0:
        return {k: float("nan") for k in
                ("net_pnl", "pnl_sum", "cagr", "calmar", "sharpe", "sharpe_raw",
                 "sortino", "max_drawdown", "ulcer", "active_frac")} | \
               {"days": 0, "active_days": 0}
    path = np.concatenate([[1.0], np.cumprod(1.0 + pnl.values)])
    peak = np.maximum.accumulate(path)
    mdd = float((1.0 - path / peak).max())
    dd = path / peak - 1.0
    sharpe = float(sharpe_from_returns(pnl.values))
    downside = pnl[pnl < 0]
    sortino = (float(pnl.mean() / downside.std(ddof=1) * np.sqrt(252))
               if len(downside) > 2 and float(downside.std(ddof=1)) > 1e-12
               else float("nan"))
    return {
        "net_pnl": float(path[-1] - 1.0),
        "pnl_sum": float(pnl.sum()),
        "cagr": float(path[-1] ** (252.0 / max(len(path), 1)) - 1.0),
        "calmar": float(calmar_from_path(path)),
        "sharpe": sharpe,
        # sharpe_raw held the raw Sharpe back when sharpe was the RUONIA excess.
        # Both are raw now; the key stays so the bench CSVs written earlier and
        # the table renderers that read them keep working unchanged.
        "sharpe_raw": sharpe,
        "sortino": sortino,
        "max_drawdown": mdd,
        "ulcer": float(np.sqrt(np.mean(dd ** 2))),
        "days": n,
        "active_days": int((pnl != 0).sum()),
        "active_frac": float((pnl != 0).mean()),
    }


def _wald_ci(acc: float, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0 or not np.isfinite(acc):
        return float("nan"), float("nan")
    se = np.sqrt(max(acc * (1.0 - acc), 0.0) / n)
    return float(acc - z * se), float(acc + z * se)


def accuracy_stats(s: pd.Series, ret: pd.Series) -> dict:
    """Directional accuracy of nonzero signals vs the realized ret_{tau+2}.

    Tested against 0.5 (paper) and against the stock's own base rate of the
    favourable outcome in the same bars (up-share for longs, down-share for
    shorts) — the second test removes the drift advantage of always-long.
    """
    realized = ret.shift(-2).reindex(s.index)
    known = realized.notna()
    up_rate = float((realized[known] > 0).mean()) if known.any() else float("nan")
    out: dict[str, float] = {
        "coverage": float((s != 0).mean()) if len(s) else float("nan"),
        "n_signals": int((s != 0).sum()),
        "up_base_rate": up_rate,
    }
    for side, mask, favourable in (
            ("long", (s > 0) & known, realized > 0),
            ("short", (s < 0) & known, realized < 0)):
        n = int(mask.sum())
        n_ok = int((favourable & mask).sum())
        acc = n_ok / n if n else float("nan")
        base = up_rate if side == "long" else 1.0 - up_rate
        lo, hi = _wald_ci(acc, n)
        out.update({
            f"n_{side}": n,
            f"acc_{side}": acc,
            f"p50_{side}": float(binomtest(n_ok, n, 0.5).pvalue) if n else float("nan"),
            f"pbase_{side}": (float(binomtest(n_ok, n, min(max(base, 1e-9), 1 - 1e-9)).pvalue)
                              if n and np.isfinite(base) else float("nan")),
            f"ci_lo_{side}": lo,
            f"ci_hi_{side}": hi,
        })
    return out


def bh_fdr(pvals: pd.Series, alpha: float = 0.05) -> pd.DataFrame:
    """Benjamini-Hochberg: returns qvals and the rejection flag per test."""
    p = pvals.dropna().sort_values()
    m = len(p)
    if m == 0:
        return pd.DataFrame(columns=["qval", "reject"])
    ranks = np.arange(1, m + 1)
    q = np.minimum.accumulate((p.values * m / ranks)[::-1])[::-1]
    thresh = p.values <= ranks / m * alpha
    k = ranks[thresh].max() if thresh.any() else 0
    out = pd.DataFrame({"qval": np.clip(q, 0, 1), "reject": ranks <= k}, index=p.index)
    return out.reindex(pvals.index)


def slice_cards(pnl: pd.Series, s: pd.Series, ret: pd.Series) -> dict[str, dict]:
    """Metric card + accuracy per slice for one stock stream."""
    cards = {}
    for which in SLICES:
        mask = slice_mask(pnl.index, which)
        sm = slice_mask(s.index, which)
        cards[which] = (stream_metrics(pnl[mask.values])
                        | accuracy_stats(s[sm.values], ret))
    return cards
