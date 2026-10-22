"""Causal VWAP fills with explicit cash/share accounting (Exp44 execution discipline).

The finale selection rule is unchanged: equal-weight top/bottom k, fixed initial
capital. Orders use previous-bar information; actual liquidity affects fills only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def simulate_vwap(scores, panel, universe, strategy, *, record=True, fee_multiplier=1.0,
                  cost_mode="net"):
    if panel.attrs.get("price_view") == "total_return_adjusted":
        raise ValueError("VWAP cash/share accounting requires ALPHA_PRICE_UNITS=raw; dividends are credited separately")
    close = panel.close.unstack("secid").sort_index()
    dates, names = close.index, close.columns
    def wide(col):
        return panel[col].unstack("secid").reindex_like(close).to_numpy(dtype=float)
    marks = close.ffill().to_numpy(dtype=float)
    observed = np.isfinite(close.to_numpy(dtype=float))
    prices, value = wide("vwap"), wide("value")
    div = np.nan_to_num(wide("dividend"))
    signal = scores.reindex_like(close).to_numpy(dtype=float)
    univ = universe.reindex_like(close).fillna(False).to_numpy(dtype=bool)
    tradeable = np.isfinite(prices) & (prices > 0) & np.isfinite(value) & (value > 0) & observed
    cost, book = strategy["costs"], strategy["book"]
    capital = float(strategy["capital_rub"])
    from foundation.costs import effective_fee
    fee = effective_fee(cost["fee"], cost_mode) * fee_multiplier
    spread = effective_fee(cost.get("spread_bps", 0.0), cost_mode) / 10000
    borrow = effective_fee(cost.get("borrow_rate_annual", 0.0), cost_mode)
    part = float(cost["participation"])
    k, budget = int(book["k_per_side"]), int(book["k_per_side"]) * float(book["side_weight"]) * capital
    adv = pd.DataFrame(value, index=dates, columns=names).rolling(
        cost["adv_window"], min_periods=min(10, cost["adv_window"])).median().shift(1).to_numpy()
    from foundation.trading_calendar import trading_mask
    permitted = trading_mask(dates)
    qty, cash = np.zeros(len(names)), capital
    daily, orders, trades, positions = [], [], [], []
    for t in np.flatnonzero(dates >= pd.Timestamp(strategy["sim_start"])):
        if t == 0:
            continue
        previous = np.nan_to_num(marks[t - 1])
        mark = np.nan_to_num(marks[t])
        before = cash + float(qty @ previous)
        previous_qty = qty.copy()
        pos = qty * previous
        frozen = (qty != 0) & ~tradeable[t - 1]
        fl, fs = frozen & (qty > 0), frozen & (qty < 0)
        nl, ns = max(k - int(fl.sum()), 0), max(k - int(fs.sum()), 0)
        eligible = univ[t - 1] & np.isfinite(signal[t - 1]) & tradeable[t - 1] & ~frozen
        candidates = np.flatnonzero(eligible)
        desired = pos.copy()
        if len(candidates) >= nl + ns:
            ranked = candidates[np.argsort(signal[t - 1, candidates], kind="stable")]
            desired = np.where(frozen, pos, 0.0)
            if nl:
                desired[ranked[-nl:]] = max(budget - pos[fl].sum(), 0.0) / nl
            if ns:
                desired[ranked[:ns]] = -max(budget + pos[fs].sum(), 0.0) / ns
        desired_qty = np.divide(desired, previous, out=qty.copy(), where=previous > 0)
        requested = desired_qty - qty if permitted[t] else np.zeros_like(qty)
        # The order quantity is fixed before today's prices/volume/close exist.
        limit = np.divide(part * np.nan_to_num(adv[t]), previous,
                          out=np.zeros_like(qty), where=previous > 0)
        order = np.clip(requested, -limit, limit)
        # A missing fill freezes that position only; the other orders can execute.
        available = np.divide(part * np.nan_to_num(value[t]), prices[t],
                              out=np.zeros_like(qty), where=tradeable[t])
        done = np.where(tradeable[t], np.clip(order, -available, available), 0.0)
        fill = np.where(tradeable[t], prices[t], 0.0)
        notionals = done * fill
        traded = float(np.abs(notionals).sum())
        commission, spread_cost = traded * fee, traded * spread
        long_div = float(np.clip(qty, 0, None) @ div[t]) * .87
        short_div = float(np.clip(-qty, 0, None) @ div[t]) * (.87 + cost["short_div_tax_gap"])
        elapsed = (dates[t] - dates[t - 1]).total_seconds() / (365 * 86400)
        borrow_cost = float(np.clip(-pos, 0, None).sum()) * borrow * elapsed
        dividend_cash = long_div - short_div
        cash += dividend_cash - float(notionals.sum()) - commission - spread_cost - borrow_cost
        qty += done
        equity = cash + float(qty @ mark)
        price_pnl = float(previous_qty @ (mark - previous))
        execution_pnl = float(done @ (mark - fill))
        pnl = price_pnl + execution_pnl + dividend_cash - commission - spread_cost - borrow_cost
        if not np.isclose(equity - before, pnl, rtol=1e-10, atol=max(1e-10, capital * 1e-12)):
            raise AssertionError(f"cash/share accounting does not reconcile at {dates[t]}")
        daily.append(dict(date=dates[t], r=pnl / capital, tau=traded / capital, equity=equity,
                          cash=cash, price_pnl=price_pnl, execution_pnl=execution_pnl,
                          dividend_cash=dividend_cash, commission=commission, spread=spread_cost,
                          borrow=borrow_cost, unfilled_quantity=float(np.abs(order - done).sum())))
        if record:
            for j in np.flatnonzero(np.abs(requested) > 1e-12):
                row = dict(date=dates[t], signal_time=dates[t - 1], secid=names[j],
                           previous_mark=previous[j], requested_quantity=requested[j],
                           order_quantity=order[j], filled_quantity=done[j])
                orders.append(row)
                if done[j] != 0:
                    trades.append({**row, "price": fill[j], "notional": notionals[j],
                                   "commission": abs(notionals[j]) * fee, "spread": abs(notionals[j]) * spread})
            for j in np.flatnonzero(qty != 0):
                positions.append(dict(date=dates[t], secid=names[j], quantity=qty[j],
                                      mark=mark[j], value=qty[j] * mark[j], price_observed=bool(observed[t, j])))
    daily_frame = pd.DataFrame(daily)
    if daily_frame.empty:
        daily_frame = pd.DataFrame(columns=["date", "r", "tau", "equity", "cash"])
    return {"daily": daily_frame.set_index("date"), "orders": pd.DataFrame(orders),
            "trades": pd.DataFrame(trades), "positions": pd.DataFrame(positions)}
