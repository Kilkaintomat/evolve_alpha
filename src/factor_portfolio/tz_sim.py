# Developed by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin (evolve_alpha).
"""ТЗ.txt portfolio simulator: top-K book with a RUONIA cash leg (long-only or long-short).

Implements the execution rules of the ТЗ point by point:
  п.8   rebalance ONLY when the set of held names changes; on that day incumbents are
        realigned to target weights and entrants bought / exits sold; between such days
        positions drift with prices;
  п.9   decide on bar t, trade on bar t+1 at the t+1 price (close or vwap basis); a weight
        adjustment below the 1% step is skipped (entrants and exits always trade);
  п.10  capital 1e9 RUB, at most 20% per name, idle cash accrues RUONIA (annual % rate,
        ACT/365 over calendar-day gaps). Two books via TZParams.side: "long" (п.10
        'стратегия лонги') and "long_short" (п.10 'стратегия шорты': bottom-K sold short,
        dollar-neutral 100/100 by default);
  п.11  a name held long into the dividend date credits dividend * 0.87 per share to cash;
        a SHORT position pays the FULL dividend to the stock lender (no tax shield);
  п.12  splits multiply the share count via the panel's shares_factor (anchored to the
        actual price-rebase day, see build_panel._split_share_factor); signed shares scale
        the same way;
  п.13  factors are trained on adj_close elsewhere; the simulator trades RAW prices;
  п.14  commission 0.03% per traded notional (both legs); execution priced off close|vwap.

Short-leg financing: the short's market value pays RUONIA + borrow_spread annually (ACT/365)
— the standard MOEX margin-short carry (кл.ставка + спред брокера/РЕПО); the sale proceeds
sit in cash and earn RUONIA, so the net carry of a hedged pair is ≈ −borrow_spread.

The simulator is stateful (positions in signed shares + cash) so a walk-forward driver can
run it in segments with per-window parameters while the book stays continuous. Daily equity
marks cash + shares at close: the unrealized PnL series of п.7, dividends and RUONIA included.

Kept in a fixed order, the daily steps are split scaling, dividends, RUONIA accrual, short
carry, the pending fill and the next decision. Unlike a vectorised backtest, the book keeps
signed share counts and a cash balance, so its state carries over between walk-forward
segments. Long positions receive 87% of each dividend, while a short position
pays the full dividend to the stock lender. If a bar is not a permitted trading day, the
pending order expires and the decision is taken again on that bar. Commission is charged on
the traded notional of both legs, and buys are scaled down so that cash never turns
negative. Held names are tracked together with their side, so a flip from long to short
counts as a change of the book. Each top-K order is placed only when the set of held names
changes, whereas the signal scheme revises weights on every rebalance. Names whose
execution price is missing or not positive on the fill day keep their previous share count.
Keeping positions between rebalances lets weights drift with prices, and changes below the
one percent step are skipped unless a name enters or exits. One row per simulated day
reports equity, fees, cash share, long and short market value, carry and dividend flows.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

COMMISSION = 0.0003          # п.14: 0.03% per traded notional
PER_NAME_CAP = 0.20          # п.10: не более 20% в одну акцию
REBALANCE_STEP = 0.01        # п.9: изменения веса меньше 1% не исполняем
CAPITAL_RUB = 1e9            # п.10
DAYS_IN_YEAR = 365.0         # RUONIA accrual convention (ACT/365)
BORROW_SPREAD = float(__import__("os").environ.get("ALPHA_BORROW_SPREAD", "0.02"))
SHORT_CARRY = os.environ.get("ALPHA_SHORT_CARRY", "full")  # full | none (см. 3b ниже)
# Tail concentration of the signal scheme: only names ranked in the top/bottom
# SIGNAL_TAIL fraction get weight, continuous inside the tails, middle abstains.
# 1.0 (default) keeps the legacy all-names book; exp_9 diagnostics showed the alpha
# lives in the tails (top-5 LS holdout excess Sharpe +0.87 vs -0.36 for the wide book).
SIGNAL_TAIL = float(__import__("os").environ.get("ALPHA_SIGNAL_TAIL", "1.0"))


@dataclass
class TZParams:
    """Per-window tunables of the strategy layer (the factor itself has none)."""
    top_k: int = 10                      # размер книги контура: top-10 / drop-1
                                         # (п.14 брал топ-30 как базовый случай; с
                                         # 2026-07-28 размер зафиксирован на 10 и
                                         # per-window перебор снят, см. TUNE_GRID)
    threshold: float = REBALANCE_STEP    # п.9: шаг ребалансировки
    per_name_cap: float = PER_NAME_CAP
    commission: float = COMMISSION
    side: str = "long"                   # "long" (п.10 'лонги') | "long_short" (п.10 'шорты')
    gross_long: float = 1.0              # LS: long-leg gross as a fraction of equity
    gross_short: float = 1.0             # LS: short-leg gross (1.0/1.0 = dollar-neutral)
    borrow_spread: float = BORROW_SPREAD # LS: short carry over RUONIA, annual (ACT/365)
    weight_scheme: str = "topk"          # "topk" | "signal" (report _2: w_i = s_i/sum|s_j|)
    signal_tail: float = SIGNAL_TAIL     # signal scheme: weight only the top/bottom tail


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
    cal_day_frac: np.ndarray     # calendar-day gap / 365 per row (short borrow accrual)
    tradeable: np.ndarray        # close present today (an order can be placed/filled)


def build_tz_data(panel: pd.DataFrame, *, price_basis: str = "close",
                  continuous_prices: bool = True) -> TZData:
    """Extract simulator arrays from the long (begin, secid) panel.

    ``continuous_prices`` describes the units of the price columns. Since 2026-07-29
    build_panel writes close/open/high/low/vwap and dividend already multiplied by
    shares_factor (build_panel._to_continuous_units), so a split no longer rebases the
    quote and the share count of a position must NOT be scaled on the rebase day: the
    adjustment is already inside the price. Pass False for a raw-quote panel (synthetic
    fixtures, historical slices) to get the old п.12 behaviour.
    """
    close = panel["close"].unstack("secid").astype(float)
    dates, names = close.index, close.columns
    div = panel["dividend"].unstack("secid").reindex(index=dates, columns=names).fillna(0.0)
    sf = panel["shares_factor"].unstack("secid").reindex(index=dates, columns=names) \
        .ffill().fillna(1.0)
    split_step = (pd.DataFrame(1.0, index=dates, columns=names) if continuous_prices
                  else (sf / sf.shift(1)).fillna(1.0))

    if price_basis == "vwap" and "vwap" in panel.columns:
        exec_px = panel["vwap"].unstack("secid").reindex(index=dates, columns=names)
        exec_px = exec_px.where(exec_px > 0).fillna(close)   # vwap gaps fall back to close
    elif price_basis == "close":
        exec_px = close
    else:
        raise ValueError(f"unknown price basis {price_basis!r} (want close or vwap)")

    ruonia = panel["ruonia"].groupby(level="begin").first().reindex(dates).ffill()
    cal_days = pd.Series(dates, index=dates).diff().dt.days.clip(lower=1.0).fillna(0.0)
    # ALPHA_RUONIA_HAIRCUT (annual pp, default 0): evolve_strategies pair-book convention —
    # capital engaged in positions accrues RUONIA minus a haircut instead of paying an
    # explicit stock-borrow rate (pair with ALPHA_BORROW_SPREAD=0 to reproduce it fully).
    haircut = float(os.environ.get("ALPHA_RUONIA_HAIRCUT", "0"))
    ruonia_daily = ((ruonia.fillna(0.0) - haircut) / 100.0
                    * cal_days / DAYS_IN_YEAR).values  # 0 on day one

    return TZData(
        dates=dates, names=names,
        close=close.values,
        exec_px=exec_px.values,
        close_ffill=close.ffill().values,
        dividend=div.values,
        split_step=split_step.values,
        ruonia_daily=ruonia_daily,
        cal_day_frac=(cal_days / DAYS_IN_YEAR).values,
        tradeable=close.notna().values,
    )


def target_weights_long(scores: np.ndarray, tradeable: np.ndarray, p: TZParams) -> np.ndarray:
    """п.10 'лонги': equal weight over the top-K names by score, capped per name.

    NaN scores abstain; names untradeable today cannot be ordered. Weights sum to at most 1;
    the remainder stays in RUONIA cash.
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


def target_weights_long_short(scores: np.ndarray, tradeable: np.ndarray, p: TZParams) -> np.ndarray:
    """п.10 'шорты': long the top-K AND short the bottom-K, equal weight per leg.

    Signed weights: +min(gross_long/k, cap) on the best K names, −min(gross_short/k, cap)
    on the worst K (defaults 1.0/1.0 = dollar-neutral 100/100, gross 2x equity). A name
    cannot sit in both legs (k is clipped to half the valid universe).
    """
    w = np.zeros(len(scores))
    valid = np.isfinite(scores) & tradeable
    k = min(p.top_k, int(valid.sum()) // 2)
    if k <= 0:
        return w
    order = [i for i in np.argsort(scores) if valid[i]]   # ascending, NaN excluded
    w[order[-k:]] = min(p.gross_long / k, p.per_name_cap)
    w[order[:k]] = -min(p.gross_short / k, p.per_name_cap)
    return w


def target_weights_signal(scores: np.ndarray, tradeable: np.ndarray, p: TZParams) -> np.ndarray:
    """Report-_2 continuous transformer: rank -> s in [-1,1] -> w_i = s_i / sum|s_j|.

    The cross-section is rank-mapped to a centered confidence s (2*rank_pct - 1, then
    demeaned so the book is exactly money-balanced), and the weight is s over the sum of
    absolute confidences: sign = side, |s| = fraction of capital, s = +/-1 saturation.
    Continuous entry by default (the report's three-class +1/0/-1 is a coarse special
    case). Gross = sum|w| = 1.0 of equity; per-name cap of п.10 still applies.

    signal_tail < 1.0 concentrates the book: only names whose rank percentile falls in
    the bottom or top tail keep their (still continuous) confidence, the middle abstains,
    and the kept confidences are re-demeaned for exact dollar-neutrality.
    """
    w = np.zeros(len(scores))
    valid = np.isfinite(scores) & tradeable
    n = int(valid.sum())
    if n < 4:
        return w
    order = scores[valid].argsort().argsort().astype(float)   # 0..n-1 among valid
    pct = (order + 1.0) / n
    s = 2.0 * pct - 1.0
    s -= s.mean()
    tail = float(p.signal_tail)
    if tail < 1.0 - 1e-12:
        keep = (pct <= tail) | (pct > 1.0 - tail)   # symmetric tails (n*tail names each)
        if keep.sum() < 4:
            return w
        s = np.where(keep, s, 0.0)
        s[keep] -= s[keep].mean()
    denom = np.abs(s).sum()
    if denom < 1e-12:
        return w
    w[valid] = s / denom
    return np.clip(w, -p.per_name_cap, p.per_name_cap)


def target_weights_signal_long(scores: np.ndarray, tradeable: np.ndarray,
                               p: TZParams) -> np.ndarray:
    """Long-only tail book (exp_14): equal weight on the top signal_tail fraction of the
    day's ranking, per-name cap of п.10, no shorts; the uninvested remainder stays in
    RUONIA cash. Mirrors validate._signal_weights_long."""
    w = np.zeros(len(scores))
    valid = np.isfinite(scores) & tradeable
    n = int(valid.sum())
    if n < 4:
        return w
    order = scores[valid].argsort().argsort().astype(float)
    pct = (order + 1.0) / n
    top = pct > 1.0 - float(p.signal_tail)
    k = int(top.sum())
    if k <= 0:
        return w
    w[np.flatnonzero(valid)[top]] = min(1.0 / k, p.per_name_cap)
    return w


def target_weights(scores: np.ndarray, tradeable: np.ndarray, p: TZParams) -> np.ndarray:
    """Dispatch per TZParams — the п.10 'быстрая замена логики' seam."""
    if p.weight_scheme == "signal_long":
        return target_weights_signal_long(scores, tradeable, p)
    if p.weight_scheme == "signal":
        return target_weights_signal(scores, tradeable, p)
    if p.side == "long_short":
        return target_weights_long_short(scores, tradeable, p)
    return target_weights_long(scores, tradeable, p)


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
        self._traded_notional = 0.0   # per-day observation set by _execute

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
        entering = (self.shares == 0) & (w != 0)
        exiting = (self.shares != 0) & (w == 0)
        small = (notional < p.threshold * eq) & ~entering & ~exiting
        delta[small] = 0.0
        delta[~can] = 0.0
        px_eff = np.where(can, px, 0.0)
        # Продажи (сокращение лонга ИЛИ открытие/наращивание шорта) приносят кэш первыми,
        # затем покупки (лонг-входы и шорт-каверы) в пределах кэша — плечо сверх заданного
        # gross не возникает, кэш не уходит в минус (комиссия покупок заложена в масштаб).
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
        self._traded_notional = sell_notional + buy_notional   # observation only
        self.shares = self.shares + sells + buys
        # состав книги учитывает сторону позиции: разворот лонг->шорт = смена состава (п.8)
        self.held_set = frozenset(
            (int(i), 1 if self.shares[i] > 0 else -1)
            for i in np.flatnonzero(self.shares != 0))
        return fee

    def run(self, i_start: int, i_stop: int, p: TZParams,
            scores_by_row: np.ndarray) -> pd.DataFrame:
        """Advance the book over rows [i_start, i_stop) with fixed params.

        scores_by_row: full (T x N) factor matrix aligned to data.dates; row t is the
        information available at the close of day t (the decision for day t+1).
        """
        d = self.data
        rows = []
        from foundation.trading_calendar import trading_mask
        permitted = trading_mask(d.dates)
        for i in range(i_start, i_stop):
            # 1) п.12: splits scale the share count on the price-rebase day
            step = d.split_step[i]
            adj = np.isfinite(step) & (step != 1.0) & (self.shares != 0)
            if adj.any():
                self.shares = np.where(adj, self.shares * step, self.shares)
            # 2) п.11: лонг получает дивиденд * 0.87; шорт платит кредитору ПОЛНЫЙ дивиденд
            div_row = d.dividend[i]
            div_long = div_short = 0.0
            if div_row.any():
                longs = np.where(self.shares > 0, self.shares, 0.0)
                shorts = np.where(self.shares < 0, self.shares, 0.0)
                div_long = float(np.nansum(longs * div_row)) * 0.87
                div_short = float(np.nansum(shorts * div_row))           # negative: debit
                self.cash += div_long
                self.cash += div_short
            # 3) п.10: idle cash accrues RUONIA
            cash_pre_ruonia = self.cash
            self.cash *= 1.0 + d.ruonia_daily[i]
            ruonia_pnl = self.cash - cash_pre_ruonia
            # 3b) LS/signal: перенос шорта. Конвенции (ALPHA_SHORT_CARRY):
            #   full   (default) — займ бумаг стоит RUONIA + borrow_spread годовых
            #   none   — займ бесплатный; плата за занятый капитал сидит в
            #            ALPHA_RUONIA_HAIRCUT (конвенция парного контура evolve_strategies)
            borrow_cost = 0.0
            if SHORT_CARRY != "none" and (p.side == "long_short"
                                          or p.weight_scheme == "signal") \
                    and (self.shares < 0).any():
                px_mark = d.close_ffill[i]
                short_mv = float(np.nansum(np.where(self.shares < 0,
                                                    -self.shares * px_mark, 0.0)))
                borrow_cost = short_mv * (d.ruonia_daily[i]
                                          + p.borrow_spread * d.cal_day_frac[i])
                self.cash -= borrow_cost
            # 4) п.9: fill yesterday's decision at today's prices
            self._traded_notional = 0.0
            cash_pre_trade = self.cash
            fee = self._execute(i, p) if self.pending is not None and permitted[i] else 0.0
            if not permitted[i]:
                self.pending = None  # expired order; the current bar decides anew below
            trade_cash = self.cash - cash_pre_trade
            # 5) decide for tomorrow. п.8: top-K книги ордерят только при смене состава;
            # непрерывная signal-схема пересматривает ВЕСА на каждом ребалансе (отчёт _2:
            # "на нём ... обновляются веса"), а мелкие поправки ниже шага п.9 отсекает
            # threshold в _execute — состав меняется редко, дрейф весов докупается редко.
            w = target_weights(scores_by_row[i], d.tradeable[i], p)
            if p.weight_scheme == "signal":
                self.pending = w
            else:
                want = frozenset((int(j), 1 if w[j] > 0 else -1)
                                 for j in np.flatnonzero(w != 0))
                if want != self.held_set:
                    self.pending = w
            eq = self.equity(i)
            # daily observation aggregates (never fed back into the book state)
            px_mark = d.close_ffill[i]
            pos = np.where(np.isfinite(px_mark), self.shares * px_mark, 0.0)
            long_mv = float(pos[pos > 0].sum())
            short_mv_mark = float(-pos[pos < 0].sum())
            rows.append((d.dates[i], eq, fee, len(self.held_set),
                         self.cash / eq if eq > 0 else 1.0,
                         long_mv, short_mv_mark,
                         int((self.shares > 0).sum()), int((self.shares < 0).sum()),
                         ruonia_pnl, borrow_cost, div_long, div_short,
                         self._traded_notional, trade_cash))
        out = pd.DataFrame(rows, columns=["date", "equity", "fee", "n_held", "cash_frac",
                                          "long_mv", "short_mv", "n_long", "n_short",
                                          "ruonia_pnl", "borrow_cost", "div_long",
                                          "div_short", "traded_notional", "trade_cash"]) \
            .set_index("date")
        out["ret"] = out["equity"].pct_change()
        return out


def simulate_span(panel: pd.DataFrame, factor_wide: pd.DataFrame, *,
                  params: TZParams | None = None, price_basis: str = "close",
                  capital: float = CAPITAL_RUB,
                  start: pd.Timestamp | None = None,
                  stop: pd.Timestamp | None = None,
                  continuous_prices: bool = True) -> pd.DataFrame:
    """One-shot convenience: fresh book simulated over [start, stop] with fixed params."""
    p = params or TZParams()
    data = build_tz_data(panel, price_basis=price_basis,
                         continuous_prices=continuous_prices)
    scores = factor_wide.reindex(index=data.dates, columns=data.names).values
    i0 = 0 if start is None else int(data.dates.searchsorted(start))
    i1 = len(data.dates) if stop is None else int(data.dates.searchsorted(stop, side="right"))
    sim = TZPortfolioSim(data, capital=capital)
    return sim.run(i0, i1, p, scores)
