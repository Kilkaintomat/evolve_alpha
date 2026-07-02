"""ТЗ.txt portfolio simulator: long-only top-K book with a RUONIA cash leg.

Implements the execution rules of the ТЗ point by point:
  п.8   rebalance ONLY when the set of held names changes; on that day incumbents are
        realigned to target weights and entrants bought / exits sold; between such days
        positions drift with prices;
  п.9   decide on bar t, trade on bar t+1 at the t+1 price (close or vwap basis); a weight
        adjustment below the 1% step is skipped (entrants and exits always trade);
  п.10  long-only, capital 1e9 RUB, at most 20% per name, idle cash accrues RUONIA
        (annual % rate, ACT/365 over calendar-day gaps); the signal->target hook is
        pluggable so a short/LS variant can drop in later;
  п.11  a name held into the dividend date credits dividend * 0.87 per share to cash;
  п.12  splits multiply the share count via the panel's shares_factor (anchored to the
        actual price-rebase day, see build_panel._split_share_factor);
  п.13  factors are trained on adj_close elsewhere; the simulator trades RAW prices;
  п.14  commission 0.03% per traded notional; execution priced off close or vwap.

The simulator is stateful (positions in shares + cash) so a walk-forward driver can run it
in segments with per-window parameters while the book stays continuous. Daily equity marks
cash + shares at close: the unrealized PnL series of п.7, dividends and RUONIA included.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

COMMISSION = 0.0003          # п.14: 0.03% per traded notional
PER_NAME_CAP = 0.20          # п.10: не более 20% в одну акцию
REBALANCE_STEP = 0.01        # п.9: изменения веса меньше 1% не исполняем
CAPITAL_RUB = 1e9            # п.10
DAYS_IN_YEAR = 365.0         # RUONIA accrual convention (ACT/365)


@dataclass
class TZParams:
    """Per-window tunables of the strategy layer (the factor itself has none)."""
    top_k: int = 30                      # п.14: берем топ 30 акций (может тюниться <= 30)
    threshold: float = REBALANCE_STEP    # п.9: шаг ребалансировки
    per_name_cap: float = PER_NAME_CAP
    commission: float = COMMISSION
    side: str = "long"                   # п.10: "шорты определю позже" — hook for later


@dataclass
class TZData:
    """Aligned wide arrays the simulator steps over (one row per trading day)."""
    dates: pd.DatetimeIndex
    names: pd.Index
    close: np.ndarray            # raw close, NaN on halts
    exec_px: np.ndarray          # execution price basis (close or vwap, NaN -> no fill)
    close_ffill: np.ndarray      # last known close for marking frozen positions
    dividend: np.ndarray         # per-share dividend on its (ex-)date, raw units
    split_step: np.ndarray       # per-day share multiplier (shares_factor_t / _{t-1})
    ruonia_daily: np.ndarray     # cash growth factor per row (rate/100 * cal_days/365)
    tradeable: np.ndarray        # close present today (an order can be placed/filled)


def build_tz_data(panel: pd.DataFrame, *, price_basis: str = "close") -> TZData:
    """Extract simulator arrays from the long (begin, secid) panel."""
    close = panel["close"].unstack("secid").astype(float)
    dates, names = close.index, close.columns
    div = panel["dividend"].unstack("secid").reindex(index=dates, columns=names).fillna(0.0)
    sf = panel["shares_factor"].unstack("secid").reindex(index=dates, columns=names) \
        .ffill().fillna(1.0)
    split_step = (sf / sf.shift(1)).fillna(1.0)

    if price_basis == "vwap" and "vwap" in panel.columns:
        exec_px = panel["vwap"].unstack("secid").reindex(index=dates, columns=names)
        exec_px = exec_px.where(exec_px > 0).fillna(close)   # vwap gaps fall back to close
    elif price_basis == "close":
        exec_px = close
    else:
        raise ValueError(f"unknown price basis {price_basis!r} (want close or vwap)")

    ruonia = panel["ruonia"].groupby(level="begin").first().reindex(dates).ffill()
    cal_days = pd.Series(dates, index=dates).diff().dt.days.clip(lower=1.0).fillna(0.0)
    ruonia_daily = (ruonia.fillna(0.0) / 100.0 * cal_days / DAYS_IN_YEAR).values  # 0 on day one

    return TZData(
        dates=dates, names=names,
        close=close.values,
        exec_px=exec_px.values,
        close_ffill=close.ffill().values,
        dividend=div.values,
        split_step=split_step.values,
        ruonia_daily=ruonia_daily,
        tradeable=close.notna().values,
    )


def target_weights_long(scores: np.ndarray, tradeable: np.ndarray, p: TZParams) -> np.ndarray:
    """п.10 'лонги': equal weight over the top-K names by score, capped per name.

    NaN scores abstain; names untradeable today cannot be ordered. Weights sum to at most 1;
    the remainder stays in RUONIA cash. Swap this function to change strategy logic (п.10:
    the framework must allow a fast replacement, e.g. a short leg).
    """
    w = np.zeros(len(scores))
    valid = np.isfinite(scores) & tradeable
    k = min(p.top_k, int(valid.sum()))
    if k <= 0:
        return w
    order = np.argsort(scores)          # NaN excluded via valid mask below
    picked = [i for i in order[::-1] if valid[i]][:k]
    w[picked] = min(1.0 / k, p.per_name_cap)
    return w


@dataclass
class TZPortfolioSim:
    """Stateful daily simulator; run() advances over a date span and returns daily rows."""
    data: TZData
    capital: float = CAPITAL_RUB
    shares: np.ndarray = field(init=False)
    cash: float = field(init=False)
    pending: np.ndarray | None = field(init=False, default=None)   # weights decided yesterday
    held_set: frozenset = field(init=False, default=frozenset())

    def __post_init__(self) -> None:
        self.shares = np.zeros(len(self.data.names))
        self.cash = float(self.capital)

    def equity(self, i: int) -> float:
        px = self.data.close_ffill[i]
        pos = np.where(np.isfinite(px), self.shares * px, 0.0)
        return float(self.cash + pos.sum())

    def _execute(self, i: int, p: TZParams) -> float:
        """Fill yesterday's decision at today's basis prices. Returns commission paid."""
        w = self.pending
        assert w is not None
        self.pending = None
        px = self.data.exec_px[i]
        can = np.isfinite(px) & (px > 0)
        eq = self.cash + float(np.nansum(np.where(can, self.shares * px,
                                                  self.shares * self.data.close_ffill[i])))
        target_shares = np.where(can, np.divide(w * eq, px, out=np.zeros_like(px), where=can), self.shares)
        delta = target_shares - self.shares
        notional = np.abs(delta) * np.where(can, px, 0.0)
        # п.9: изменения меньше шага не исполняем; входы (0 -> w) и выходы (w -> 0) торгуются всегда
        entering = (self.shares == 0) & (w > 0)
        exiting = (self.shares > 0) & (w == 0)
        small = (notional < p.threshold * eq) & ~entering & ~exiting
        delta[small] = 0.0
        delta[~can] = 0.0
        px_eff = np.where(can, px, 0.0)
        # п.10: плечо не предусмотрено — сначала продажи, затем покупки в пределах кэша
        # (комиссия покупок заложена в масштаб, кэш не уходит в минус).
        sells = np.where(delta < 0, delta, 0.0)
        buys = np.where(delta > 0, delta, 0.0)
        sell_notional = float((-sells * px_eff).sum())
        fee = sell_notional * p.commission
        self.cash += sell_notional - fee
        buy_notional = float((buys * px_eff).sum())
        if buy_notional > 0:
            afford = max(self.cash, 0.0) / (buy_notional * (1.0 + p.commission))
            scale = min(1.0, afford)
            buys *= scale
            buy_notional *= scale
            buy_fee = buy_notional * p.commission
            fee += buy_fee
            self.cash -= buy_notional + buy_fee
        self.shares = self.shares + sells + buys
        self.held_set = frozenset(np.flatnonzero(self.shares > 0).tolist())
        return fee

    def run(self, i_start: int, i_stop: int, p: TZParams,
            scores_by_row: np.ndarray) -> pd.DataFrame:
        """Advance the book over rows [i_start, i_stop) with fixed params.

        scores_by_row: full (T x N) factor matrix aligned to data.dates; row t is the
        information available at the close of day t (the decision for day t+1).
        """
        d = self.data
        rows = []
        for i in range(i_start, i_stop):
            # 1) п.12: splits scale the share count on the price-rebase day
            step = d.split_step[i]
            adj = np.isfinite(step) & (step != 1.0) & (self.shares != 0)
            if adj.any():
                self.shares = np.where(adj, self.shares * step, self.shares)
            # 2) п.11: dividends of names held INTO this date, taxed at 13%
            div_row = d.dividend[i]
            if div_row.any():
                self.cash += float(np.nansum(self.shares * div_row)) * 0.87
            # 3) п.10: idle cash accrues RUONIA
            self.cash *= 1.0 + d.ruonia_daily[i]
            # 4) п.9: fill yesterday's decision at today's prices
            fee = self._execute(i, p) if self.pending is not None else 0.0
            # 5) decide for tomorrow; п.8: order only when the composition changes
            w = target_weights_long(scores_by_row[i], d.tradeable[i], p)
            want = frozenset(np.flatnonzero(w > 0).tolist())
            if want != self.held_set:
                self.pending = w
            eq = self.equity(i)
            rows.append((d.dates[i], eq, fee, len(self.held_set), self.cash / eq if eq > 0 else 1.0))
        out = pd.DataFrame(rows, columns=["date", "equity", "fee", "n_held", "cash_frac"]) \
            .set_index("date")
        out["ret"] = out["equity"].pct_change()
        return out


def simulate_span(panel: pd.DataFrame, factor_wide: pd.DataFrame, *,
                  params: TZParams | None = None, price_basis: str = "close",
                  capital: float = CAPITAL_RUB,
                  start: pd.Timestamp | None = None,
                  stop: pd.Timestamp | None = None) -> pd.DataFrame:
    """One-shot convenience: fresh book simulated over [start, stop] with fixed params."""
    p = params or TZParams()
    data = build_tz_data(panel, price_basis=price_basis)
    scores = factor_wide.reindex(index=data.dates, columns=data.names).values
    i0 = 0 if start is None else int(data.dates.searchsorted(start))
    i1 = len(data.dates) if stop is None else int(data.dates.searchsorted(stop, side="right"))
    sim = TZPortfolioSim(data, capital=capital)
    return sim.run(i0, i1, p, scores)
