# Developed by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin (evolve_alpha).
"""Dual-ranking beta-neutral book.

The regular B2 book ranks both sleeves with one scalar: the top tail is long and the
bottom tail is short.  This module keeps the same execution, retention, beta projection,
gross and fee conventions, but accepts two independent scores:

* ``long_score`` -- larger means a better long candidate;
* ``short_score`` -- larger means a better short candidate.

The two candidate sets are made disjoint before the usual top-K/drop-N retention rule is
applied.  This isolates the research question (one ranker versus two) from changes in the
portfolio simulator.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from foundation.annualization import ANNUAL_BARS
from foundation.eval_protocol import EVAL_PROTOCOL
from foundation.market_series import market_return
from foundation.universe import liquid_mask
from factor_portfolio.beta_neutral import (
    BetaNeutralResult,
    CAP,
    FEE,
    N_DROP,
    TOP_K,
    _realized_beta,
    membership_weights,
    shrink_beta,
)


def select_disjoint_sleeves(long_row: np.ndarray, short_row: np.ndarray,
                            live: np.ndarray, top_k: int) -> tuple[set[int], set[int], int]:
    """Select disjoint top-K sets from two scores.

    Conflicts are resolved by a deterministic global merge of within-head percentile
    ranks.  A name is assigned to the head where it appears first; the other head then
    backfills from its next candidate.  ``overlap`` is the raw intersection size before
    conflict resolution and is useful as a model diagnostic.
    """
    cand = np.flatnonzero(live)
    if cand.size < 2 * top_k:
        return set(), set(), 0

    order_l = cand[np.argsort(-long_row[cand], kind="stable")]
    order_s = cand[np.argsort(-short_row[cand], kind="stable")]
    raw_l = set(order_l[:top_k].tolist())
    raw_s = set(order_s[:top_k].tolist())
    overlap = len(raw_l & raw_s)

    n = len(cand)
    merged: list[tuple[float, float, int, int]] = []
    # confidence is a within-head percentile.  The z-like second key breaks the rare
    # equal-percentile conflict without systematically favouring either sleeve.
    for side, order, values in ((0, order_l, long_row), (1, order_s, short_row)):
        vals = values[cand]
        med = float(np.nanmedian(vals))
        mad = float(np.nanmedian(np.abs(vals - med)))
        scale = mad if mad > 1e-12 else float(np.nanstd(vals))
        scale = scale if scale > 1e-12 else 1.0
        for rank, idx in enumerate(order):
            confidence = 1.0 - rank / max(n - 1, 1)
            strength = (float(values[idx]) - med) / scale
            merged.append((confidence, strength, side, int(idx)))
    merged.sort(key=lambda x: (-x[0], -x[1], x[2], x[3]))

    longs: set[int] = set()
    shorts: set[int] = set()
    assigned: set[int] = set()
    for _, _, side, idx in merged:
        if idx in assigned:
            continue
        sleeve = longs if side == 0 else shorts
        if len(sleeve) >= top_k:
            continue
        sleeve.add(idx)
        assigned.add(idx)
        if len(longs) >= top_k and len(shorts) >= top_k:
            break
    return longs, shorts, overlap


def simulate_dual_rank_beta_neutral(
    long_score: pd.DataFrame,
    short_score: pd.DataFrame,
    panel: pd.DataFrame,
    *,
    sim_start=None,
    sim_stop=None,
    top_k: int = TOP_K,
    n_drop: int = N_DROP,
    cap_mode: str = "scale",
) -> BetaNeutralResult:
    """Run the B2 mechanics with separately ranked long and short sleeves.

    ``cap_mode`` is passed to ``membership_weights``: "scale" holds the 20% name cap by
    shrinking the book, "legacy" reproduces the numbers computed before 2026-09-29.
    """
    ret = panel["ret"].unstack("secid")
    mkt = market_return(panel).reindex(ret.index).fillna(0.0)
    universe = liquid_mask(panel).reindex(index=ret.index, columns=ret.columns,
                                           fill_value=False)
    long_score = long_score.reindex(index=ret.index, columns=ret.columns).where(universe)
    short_score = short_score.reindex(index=ret.index, columns=ret.columns).where(universe)
    beta = shrink_beta(ret, mkt).where(universe)

    l_a = long_score.to_numpy(dtype=float)
    s_a = short_score.to_numpy(dtype=float)
    b_a = beta.to_numpy(dtype=float)
    r_a = np.nan_to_num(ret.to_numpy(dtype=float), nan=0.0)
    n_bars, n_names = ret.shape
    lag = max(EVAL_PROTOCOL.exec_lag_bars - 1, 1)

    held_l: set[int] = set()
    held_s: set[int] = set()
    cur = np.zeros(n_names, dtype=float)
    rows = np.zeros((n_bars, n_names), dtype=float)
    gross_path = np.zeros(n_bars)
    turn_path = np.zeros(n_bars)
    long_path = np.zeros(n_bars)
    short_path = np.zeros(n_bars)
    gl_path = np.zeros(n_bars)
    gs_path = np.zeros(n_bars)
    retentions: list[float] = []
    unconverged = 0
    n_rebalances = 0
    cap_hit = 0
    purged = 0
    overlap_total = 0
    selection_bars = 0

    for i in range(n_bars):
        if i:
            w_long = np.where(cur > 0.0, cur, 0.0)
            w_short = np.where(cur < 0.0, cur, 0.0)
            long_path[i] = float((w_long * r_a[i]).sum())
            short_path[i] = float((w_short * r_a[i]).sum())
            gl_path[i] = float(w_long.sum())
            gs_path[i] = float(-w_short.sum())
            pnl = long_path[i] + short_path[i]
            gross_path[i] = pnl
            equity = 1.0 + pnl
            cur = (cur * (1.0 + r_a[i]) / equity) if abs(equity) > 1e-9 else cur

        j = i - lag
        if j >= 0:
            ls = l_a[j]
            ss = s_a[j]
            live = np.isfinite(ls) & np.isfinite(ss) & np.isfinite(b_a[i])
            forced = [x for x in (held_l | held_s) if not live[x]]
            if forced:
                held_l.difference_update(forced)
                held_s.difference_update(forced)
                purged += len(forced)

            if int(live.sum()) >= 2 * top_k + 2:
                top_l, top_s, overlap = select_disjoint_sleeves(ls, ss, live, top_k)
                overlap_total += overlap
                selection_bars += 1

                out_l = sorted((x for x in held_l if x not in top_l),
                               key=lambda x: ls[x])[:n_drop]
                out_s = sorted((x for x in held_s if x not in top_s),
                               key=lambda x: ss[x])[:n_drop]
                held_l.difference_update(out_l)
                held_s.difference_update(out_s)
                before = (len(held_l), len(held_s))

                order_l = np.flatnonzero(live)
                order_l = order_l[np.argsort(-ls[order_l], kind="stable")]
                order_s = np.flatnonzero(live)
                order_s = order_s[np.argsort(-ss[order_s], kind="stable")]
                for x in order_l:
                    if len(held_l) >= top_k:
                        break
                    if int(x) in top_l and int(x) not in held_l and int(x) not in held_s:
                        held_l.add(int(x))
                for x in order_s:
                    if len(held_s) >= top_k:
                        break
                    if int(x) in top_s and int(x) not in held_s and int(x) not in held_l:
                        held_s.add(int(x))

                changed = (bool(out_l or out_s) or bool(forced)
                           or (len(held_l), len(held_s)) != before)
                if changed and held_l and held_s:
                    tgt, ok, retention = membership_weights(held_l, held_s, b_a[i], n_names,
                                                            cap_mode=cap_mode)
                    if np.abs(tgt).sum() > 1e-12:
                        turn_path[i] = float(np.abs(tgt - cur).sum())
                        cur = tgt
                        retentions.append(retention)
                        n_rebalances += 1
                        cap_hit += int(np.abs(tgt).max() > CAP + 1e-9)
                    if not ok:
                        unconverged += 1
        rows[i] = cur

    weights = pd.DataFrame(rows, index=ret.index, columns=ret.columns)
    gross_ret = pd.Series(gross_path, index=ret.index)
    dw = pd.Series(turn_path, index=ret.index)
    leg = pd.DataFrame({"long": long_path, "short": short_path,
                        "gl": gl_path, "gs": gs_path}, index=ret.index)
    net = gross_ret - FEE * dw
    net_rebate = net

    if sim_start is not None:
        keep = net.index >= pd.Timestamp(sim_start)
        net, net_rebate, dw = net[keep], net_rebate[keep], dw[keep]
        weights_w, leg = weights[keep], leg[keep]
    else:
        weights_w = weights
    if sim_stop is not None:
        keep = net.index <= pd.Timestamp(sim_stop)
        net, net_rebate, dw = net[keep], net_rebate[keep], dw[keep]
        weights_w, leg = weights_w.loc[net.index], leg.loc[net.index]

    m = mkt.reindex(net.index).fillna(0.0)
    realized_beta, tstat = _realized_beta(net, m)
    path = (1.0 + net).cumprod()
    peak = path.cummax()
    metrics = {
        "net_pnl": float(path.iloc[-1] - 1.0) if len(path) else 0.0,
        "max_drawdown": float((1.0 - path / peak).max()) if len(path) else 0.0,
        "sharpe": float(net.mean() / net.std(ddof=1) * np.sqrt(ANNUAL_BARS))
        if len(net) > 2 and float(net.std(ddof=1)) > 1e-12 else float("nan"),
        "net_pnl_rebate": float((1.0 + net_rebate).prod() - 1.0) if len(net_rebate) else 0.0,
        "gross_mean": float(weights_w.abs().sum(axis=1).mean()) if len(weights_w) else 0.0,
        "turnover_ann": float(dw.mean() * ANNUAL_BARS) if len(dw) else 0.0,
        "realized_beta": realized_beta,
        "realized_beta_tstat": tstat,
        "unconverged_bars": int(unconverged),
        "n_rebalances": float(n_rebalances),
        "cap_violation_frac": float(cap_hit / n_rebalances) if n_rebalances else 0.0,
        "forced_exits": float(purged),
        "signal_retention": float(np.mean(retentions)) if retentions else 0.0,
        "top_k": float(top_k),
        "n_drop": float(n_drop),
        "raw_overlap_per_bar": float(overlap_total / selection_bars) if selection_bars else 0.0,
        "raw_overlap_frac": float(overlap_total / (selection_bars * top_k))
        if selection_bars and top_k else 0.0,
        "long_ann": float(leg["long"].mean() * ANNUAL_BARS) if len(leg) else 0.0,
        "short_ann": float(leg["short"].mean() * ANNUAL_BARS) if len(leg) else 0.0,
        "long_excess_ann": float((leg["long"] - leg["gl"] * m).mean() * ANNUAL_BARS)
        if len(leg) else 0.0,
        "short_excess_ann": float((leg["short"] + leg["gs"] * m).mean() * ANNUAL_BARS)
        if len(leg) else 0.0,
    }
    return BetaNeutralResult(weights=weights, net=net, net_rebate=net_rebate,
                             realized_beta=realized_beta, realized_beta_tstat=tstat,
                             unconverged_bars=int(unconverged), metrics=metrics)
