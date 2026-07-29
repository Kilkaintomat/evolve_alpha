"""Execution modes for per-stock signal streams.

Mode A (daily repositioning, protocol lag): position during bar t is
s_{t-2} (decided at close t-2, filled at close t-1). Daily pnl in return
units on unit notional: pnl_t = pos_t * ret_t - fee * |pos_{t+1} - pos_t|,
the turnover leg booked at its fill bar t.

Mode B (paper bracket orders): a nonzero signal at bar tau opens a position
at close(tau+1); Profit-Taker / Stop-Loss levels are checked on bars
tau+2 .. tau+1+MHP against raw High/Low (prices are continuous-unit, not
dividend-adjusted); both hit in one bar -> SL (conservative); a gap through
the level fills at that bar's open; expiry exits at close(tau+1+MHP).
An opposite signal flips at the next close (2 fee legs). Dividends paid
while the position is open are credited dir * 0.87 * div / entry (long
receives, short pays), matching the 0.87 haircut embedded in panel ret.

The engine keeps a mark price per scenario: every bar an open position
accrues dir * (P_end - mark + 0.87*div) / entry, so suspension gaps (NaN
bars, e.g. Feb-Mar 2022) neither drop nor double-count pnl. All state is
vectorized across the PT/SL/MHP scenario axis: the 64-scenario grid costs
one bar loop of numpy ops.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import TSAlphaConfig


def mode_a_stream(s: pd.Series, ret: pd.Series, fee: float) -> pd.Series:
    """Daily pnl of the repositioning strategy on unit notional."""
    s = s.reindex(ret.index).fillna(0.0)
    pos = s.shift(2).fillna(0.0)
    dpos = s.shift(1).fillna(0.0) - pos          # trade executed at close of bar t
    pnl = pos * ret.fillna(0.0) - fee * dpos.abs()
    return pnl.rename("pnl")


@dataclass
class BracketParams:
    pt: float          # profit-taker, return units (e.g. 0.03 = +3% from entry)
    sl: float          # stop-loss magnitude, return units (positive number)
    mhp: int           # maximum holding period, bars after the entry bar


def _bracket_engine(signal: np.ndarray, open_: np.ndarray, high: np.ndarray,
                    low: np.ndarray, close: np.ndarray, div: np.ndarray,
                    pt: np.ndarray, sl: np.ndarray, mhp: np.ndarray,
                    fee: float, div_credit: float,
                    record_trades: bool = False
                    ) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    """Vectorized bracket simulation.

    signal: (T,) ternary decisions per bar (already thresholded).
    pt/sl/mhp: (S,) scenario axis. Returns (pnl matrix (T,S), dir matrix
    (T,S) of the position held during each bar, trade log). The trade log is
    filled only when record_trades and S == 1.
    """
    T, S = len(signal), len(pt)
    pnl = np.zeros((T, S))
    dir_held = np.zeros((T, S), dtype=np.int8)
    dirs = np.zeros(S, dtype=np.float64)
    entry = np.full(S, np.nan)
    mark = np.full(S, np.nan)
    entry_bar = np.full(S, -1, dtype=np.int64)
    held = np.zeros(S, dtype=np.int64)
    pend = np.zeros(S, dtype=np.int8)            # decision from bar t-1, fills at close t
    trades: list[dict] = []
    scalar_log = record_trades and S == 1
    valid = np.isfinite(open_) & np.isfinite(high) & np.isfinite(low) & np.isfinite(close)

    def _log(k: int, t: int, price: float, reason: str) -> None:
        trades.append({"entry_bar": int(entry_bar[k]), "exit_bar": t,
                       "dir": int(dirs[k]), "entry": float(entry[k]),
                       "exit": float(price), "reason": reason,
                       "bars_held": int(held[k])})

    for t in range(T):
        if not valid[t]:
            continue                              # suspension: state carries untouched
        dv = float(div[t]) if np.isfinite(div[t]) else 0.0
        o, h, l, c = open_[t], high[t], low[t], close[t]

        open_mask = dirs != 0.0
        if open_mask.any():
            dir_held[t] = dirs.astype(np.int8)
            held[open_mask] += 1
            d = dirs
            lvl_pt = entry * (1.0 + d * pt)
            lvl_sl = entry * (1.0 - d * sl)
            is_long = d > 0
            pt_gap = np.where(is_long, o >= lvl_pt, o <= lvl_pt) & open_mask
            sl_gap = np.where(is_long, o <= lvl_sl, o >= lvl_sl) & open_mask & ~pt_gap
            pt_hit = np.where(is_long, h >= lvl_pt, l <= lvl_pt) & open_mask
            sl_hit = np.where(is_long, l <= lvl_sl, h >= lvl_sl) & open_mask
            both = pt_hit & sl_hit & ~pt_gap & ~sl_gap
            pt_only = pt_hit & ~sl_hit & ~pt_gap & ~sl_gap
            sl_only = sl_hit & ~pt_hit & ~pt_gap & ~sl_gap
            exit_price = np.select(
                [pt_gap, sl_gap, both, pt_only, sl_only],
                [o, o, lvl_sl, lvl_pt, lvl_sl], default=np.nan)
            trig = open_mask & np.isfinite(exit_price)
            expire = open_mask & ~trig & (held >= mhp)
            stay = open_mask & ~trig & ~expire

            if trig.any():
                pnl[t, trig] += (d[trig] * (exit_price[trig] - mark[trig]
                                            + div_credit * dv) / entry[trig] - fee)
                if scalar_log and trig[0]:
                    reason = ("pt_gap" if pt_gap[0] else "sl_gap" if sl_gap[0]
                              else "both_sl" if both[0] else "pt" if pt_only[0]
                              else "sl")
                    _log(0, t, float(exit_price[0]), reason)
            if expire.any():
                pnl[t, expire] += (d[expire] * (c - mark[expire]
                                                + div_credit * dv) / entry[expire] - fee)
                if scalar_log and expire[0]:
                    _log(0, t, float(c), "mhp")
            if stay.any():
                pnl[t, stay] += d[stay] * (c - mark[stay]
                                           + div_credit * dv) / entry[stay]
                mark[stay] = c
            done = trig | expire
            if done.any():
                dirs[done] = 0.0
                entry[done] = np.nan
                mark[done] = np.nan
                held[done] = 0
                entry_bar[done] = -1

        # fills at close t for decisions made at the previous bar
        pend_f = pend.astype(np.float64)
        fill_flip = (pend != 0) & (dirs == -pend_f)
        fill_entry = (pend != 0) & (dirs == 0.0)
        if fill_flip.any():
            pnl[t, fill_flip] -= fee              # exit leg (accrual already booked)
            if scalar_log and fill_flip[0]:
                _log(0, t, float(c), "flip")
        opened = fill_flip | fill_entry
        if opened.any():
            pnl[t, opened] -= fee                 # entry leg
            dirs[opened] = pend_f[opened]
            entry[opened] = c
            mark[opened] = c
            held[opened] = 0
            entry_bar[opened] = t
        pend[:] = 0

        # decision at close t: entry when flat, flip when opposite
        sig = int(signal[t])
        if sig != 0:
            pend[dirs != float(sig)] = sig

    last_valid = np.where(valid)[0]
    if len(last_valid):
        t_last = int(last_valid[-1])
        still = dirs != 0.0
        if still.any():
            pnl[t_last, still] -= fee             # accrual through t_last already booked
            if scalar_log and still[0]:
                _log(0, t_last, float(close[t_last]), "eos")
    return pnl, dir_held, trades


def _ohlc_arrays(panel_stock: pd.DataFrame, index: pd.DatetimeIndex
                 ) -> tuple[np.ndarray, ...]:
    o = panel_stock["open"].reindex(index).to_numpy(dtype=float)
    h = panel_stock["high"].reindex(index).to_numpy(dtype=float)
    l = panel_stock["low"].reindex(index).to_numpy(dtype=float)
    c = panel_stock["close"].reindex(index).to_numpy(dtype=float)
    d = panel_stock["dividend"].reindex(index).fillna(0.0).to_numpy(dtype=float)
    return o, h, l, c, d


def bracket_sim(s: pd.Series, panel_stock: pd.DataFrame, bp: BracketParams,
                cfg: TSAlphaConfig) -> tuple[pd.Series, pd.Series, pd.DataFrame]:
    """Final single-scenario simulation.

    Returns (daily pnl, dir held during each bar, trade log).
    """
    index = panel_stock.index
    sig = s.reindex(index).fillna(0.0).to_numpy(dtype=float).astype(np.int8)
    o, h, l, c, d = _ohlc_arrays(panel_stock, index)
    pnl, dir_held, trades = _bracket_engine(
        sig, o, h, l, c, d, np.array([bp.pt]), np.array([bp.sl]),
        np.array([bp.mhp], dtype=np.int64), cfg.fee, cfg.div_credit,
        record_trades=True)
    tr = pd.DataFrame(trades)
    if len(tr):
        tr["entry_date"] = index[tr["entry_bar"].values]
        tr["exit_date"] = index[tr["exit_bar"].values]
        tr["ret_trade"] = tr["dir"] * (tr["exit"] - tr["entry"]) / tr["entry"]
    return (pd.Series(pnl[:, 0], index=index, name="pnl"),
            pd.Series(dir_held[:, 0], index=index, name="dir"), tr)


def grid_search_bracket(s_train: pd.Series, panel_stock: pd.DataFrame,
                        sigma: float, cfg: TSAlphaConfig) -> BracketParams:
    """Pick PT/SL/MHP on the train window only; sigma is the trailing vol.

    Ties (within 1e-9 of the best net Sharpe) resolve toward larger PT and
    MHP: fewer, longer trades.
    """
    from foundation.scoring import sharpe_from_returns

    index = s_train.index
    stock = panel_stock.reindex(index)
    sig = s_train.fillna(0.0).to_numpy(dtype=float).astype(np.int8)
    o, h, l, c, d = _ohlc_arrays(stock, index)

    combos = [(pm * sigma, sm * sigma, m)
              for pm in cfg.pt_mults for sm in cfg.sl_mults for m in cfg.mhp_grid]
    pt = np.array([x[0] for x in combos])
    sl = np.array([x[1] for x in combos])
    mhp = np.array([x[2] for x in combos], dtype=np.int64)
    pnl, _, _ = _bracket_engine(sig, o, h, l, c, d, pt, sl, mhp,
                                cfg.fee, cfg.div_credit)
    sharpes = np.array([sharpe_from_returns(pnl[:, k]) for k in range(len(combos))])
    finite = np.isfinite(sharpes)
    if not finite.any():
        return BracketParams(pt=float(2.0 * sigma), sl=float(3.0 * sigma), mhp=10)
    best = float(np.nanmax(sharpes[finite]))
    cand = np.where(sharpes >= best - 1e-9)[0]
    k = cand[np.lexsort((mhp[cand], pt[cand]))[-1]]
    return BracketParams(pt=float(pt[k]), sl=float(sl[k]), mhp=int(mhp[k]))
