"""Walk-forward window geometry and ternary labels.

Trade blocks are calendar quarters; the train window is the trailing
``train_bars`` bars strictly before the block. A label at bar t uses
ret_{t+2}, so the last ``embargo`` (=2) bars before any evaluation block are
dropped from the labeled set (project convention trim_window_tail):

  [ ... inner_train ... |embargo| inner_val (63) |embargo| trade quarter ... ]

The last labeled train bar's return is realized strictly before the first
trade decision; the same trim separates inner_train from inner_val so early
stopping never sees a label overlapping its validation bars.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import TSAlphaConfig


@dataclass(frozen=True)
class Window:
    quarter: str                      # e.g. "2019Q1"
    train_dates: pd.DatetimeIndex     # all labeled rows (inner_train + gap + inner_val)
    inner_train_dates: pd.DatetimeIndex
    inner_val_dates: pd.DatetimeIndex
    trade_dates: pd.DatetimeIndex


def quarter_windows(dates: pd.DatetimeIndex, cfg: TSAlphaConfig, *,
                    first_quarter: str | None = None,
                    last_quarter: str | None = None) -> list[Window]:
    """Quarter-aligned walk-forward windows over a (sorted, unique) date index."""
    dates = pd.DatetimeIndex(dates).sort_values().unique()
    periods = dates.to_period("Q")
    first = pd.Period(first_quarter or cfg.first_trade_quarter, freq="Q")
    last = pd.Period(last_quarter, freq="Q") if last_quarter else periods.max()

    windows: list[Window] = []
    for q in pd.period_range(first, last, freq="Q"):
        in_q = dates[periods == q]
        if len(in_q) == 0:
            continue
        pos = int(np.searchsorted(dates, in_q[0]))
        avail = dates[:pos]
        if len(avail) < cfg.min_train_bars + cfg.embargo:
            continue
        window_bars = avail[-cfg.train_bars - cfg.embargo:]
        labeled = window_bars[:-cfg.embargo]           # labels realized before trade start
        if len(labeled) < cfg.min_train_bars:
            continue
        inner_val = labeled[-cfg.inner_val_bars:]
        head = labeled[:-cfg.inner_val_bars]
        inner_train = head[:-cfg.embargo] if len(head) > cfg.embargo else head[:0]
        if len(inner_train) < cfg.inner_val_bars:      # not enough to fit anything
            continue
        windows.append(Window(str(q), labeled, inner_train, inner_val, in_q))
    return windows


def make_labels(fwd: pd.Series, rows: pd.DatetimeIndex, band_q: float
                ) -> tuple[pd.Series, float]:
    """Ternary labels on ``rows`` from the stock's forward return series.

    ``fwd`` must already be the protocol-lagged target (ret.shift(-2)).
    theta is the band_q quantile of |fwd| over the given rows only.
    """
    vals = fwd.reindex(rows)
    theta = float(np.nanquantile(np.abs(vals.dropna().values), band_q)) \
        if vals.notna().any() else float("nan")
    y = pd.Series(np.nan, index=rows, dtype=float)
    ok = vals.notna()
    y[ok] = np.sign(vals[ok]).where(np.abs(vals[ok]) > theta, 0.0)
    return y, theta
