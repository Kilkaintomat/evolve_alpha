"""Long-only top-k / drop-n daily backtest with qlib TopkDropoutStrategy mechanics.

Phase-5 experiment contour (Martin ratio / net_pnl - lambda*Ulcer fitnesses). The
mechanics mirror qlib.contrib.strategy.signal_strategy.TopkDropoutStrategy
(reference copy: .planning/phases/05-martin-ulcer-experiments/qlib_signal_strategy_reference.py):

- hold exactly ``k`` names, at most ``n_drop`` swaps per bar;
- sell the worst-scored held name that fell out of the combined top-k
  (qlib ``method_sell="bottom"``), buy the best-scored not-held name
  (``method_buy="top"``), sale proceeds fund the buy on the same bar
  (qlib: ``cash += trade_val - trade_cost`` then ``value = cash / len(buy)``);
- the equal share is allocated AT BUY TIME ONLY; held positions are never
  re-equalized, so weights drift with prices (user decision 2026-07-17:
  "как в qlib, равная доля на входе без выравнивания");
- full investment instead of qlib's 5% ``risk_degree`` buffer: the only cash
  reserve is the buy-side fee (budget per buy = cash/len(buy)/(1+fee),
  user decision: "под комиссии оставь чтобы хватало на 3bp");
- fee charged on BOTH sides of every trade (default 3 bp, user decision);
- idle cash earns nothing: no RUONIA parking (user decision);
- dividends are credited to cash at ``div_tax`` (0.87, tz_sim convention);
- T+1 close fills, tz_sim convention: the score of bar tau trades at the close
  of bar tau+1, so the first return earned by the new position is tau+1 -> tau+2.

The simulator is deliberately independent from TZPortfolioSim: tz_sim.py stays
byte-identical for the exp11/12 contour.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from foundation.market_series import ruonia_daily_rate
from foundation.scoring import calmar_from_path, sharpe_from_returns

ANNUAL_DAYS = 252
_UI_FLOOR = 1e-3  # Ulcer floor: a near-zero-drawdown path would explode the ratio


def _ulcer_index(path: np.ndarray) -> float:
    """Ulcer Index in return fractions: sqrt(mean(drawdown^2)) over the path."""
    if path.size == 0:
        return 0.0
    peak = np.maximum.accumulate(path)
    dd = path / peak - 1.0  # <= 0
    return float(np.sqrt(np.mean(dd * dd)))


def simulate_topk_dropout(
    factor: pd.DataFrame,
    panel: pd.DataFrame,
    *,
    k: int = 10,
    n_drop: int = 1,
    fee: float = 3e-4,
    div_tax: float = 0.87,
    sim_start: str | pd.Timestamp | None = None,
) -> dict[str, object]:
    """Run the long-only top-k/drop-n book of ``factor`` over ``panel``.

    ``factor`` is wide (begin x secid, higher = better). Returns a dict with the
    daily net-return series ("net"), the equity path ("equity") and the metric
    card (net_pnl fraction, cagr, ulcer, martin over RUONIA, sharpe/sortino on
    RUONIA-excess returns, mdd, turnover, swaps, fees).
    """
    ret_wide = panel["ret"].unstack("secid")
    factor = factor.reindex(index=ret_wide.index, columns=ret_wide.columns)

    # dividend cash relative to the previous close (position-value yield), taxed
    div_wide = panel["dividend"].unstack("secid").reindex_like(ret_wide)
    close_prev = panel["close"].unstack("secid").reindex_like(ret_wide).shift(1)
    div_yield = (div_wide / close_prev).fillna(0.0).clip(lower=0.0) * div_tax

    ruonia = ruonia_daily_rate(panel).reindex(ret_wide.index).fillna(0.0)

    # T+1 close fill: the score traded at close of bar t is the factor of bar t-1
    score_wide = factor.shift(1)

    if sim_start is not None:
        keep = ret_wide.index >= pd.Timestamp(sim_start)
        ret_wide, score_wide = ret_wide.loc[keep], score_wide.loc[keep]
        div_yield, ruonia = div_yield.loc[keep], ruonia.loc[keep]

    dates = ret_wide.index
    cols = list(ret_wide.columns)
    ret_a = np.nan_to_num(ret_wide.to_numpy(dtype=float), nan=0.0)
    listed = ret_wide.notna().to_numpy()
    score_a = score_wide.to_numpy(dtype=float)
    div_a = np.nan_to_num(div_yield.to_numpy(dtype=float), nan=0.0)

    n_assets = len(cols)
    pos = np.zeros(n_assets)  # position values in units of initial capital
    cash = 1.0
    held: set[int] = set()

    equity_path: list[float] = []
    held_path: list[int] = []
    fees_total = 0.0
    swaps_total = 0
    traded_notional = 0.0

    for t in range(len(dates)):
        # 1) price move + dividends of the bar accrue to the standing book
        pos_prev = pos.copy()
        pos = pos * (1.0 + ret_a[t])
        cash += float((pos_prev * div_a[t]).sum())

        # 2) trade at the close, qlib TopkDropoutStrategy selection
        s = score_a[t]
        held_list = sorted(held, key=lambda j: (-(s[j] if np.isfinite(s[j]) else -np.inf)))
        buyable = [j for j in range(n_assets)
                   if j not in held and np.isfinite(s[j]) and listed[t, j]]
        buyable.sort(key=lambda j: -s[j])

        n_today = max(k - len(held_list) + n_drop, 0)
        today = buyable[:n_today]

        # combined descending ranking of held + candidates; held names outside
        # the combined top-k are sell candidates (worst held first, cap n_drop)
        comb = sorted(held_list + today,
                      key=lambda j: (-(s[j] if np.isfinite(s[j]) else -np.inf)))
        outside = set(comb[k:])
        sell = [j for j in reversed(held_list) if j in outside][:n_drop]

        n_buy = min(len(sell) + k - len(held_list), len(today))
        buy = today[:n_buy]

        for j in sell:
            proceeds = pos[j] * (1.0 - fee)
            fees_total += pos[j] * fee
            traded_notional += pos[j]
            cash += proceeds
            pos[j] = 0.0
            held.discard(j)
            swaps_total += 1

        if buy and cash > 1e-12:
            budget = cash / len(buy)          # qlib: value = cash / len(buy)
            invest = budget / (1.0 + fee)     # reserve exactly the 3bp buy fee
            for j in buy:
                pos[j] += invest
                cash -= invest * (1.0 + fee)
                fees_total += invest * fee
                traded_notional += invest
                held.add(j)

        equity_path.append(float(pos.sum() + cash))
        held_path.append(len(held))

    equity = pd.Series(equity_path, index=dates, name="equity")
    net = equity.pct_change().fillna(equity.iloc[0] - 1.0 if len(equity) else 0.0)
    path = (equity / (equity.iloc[0] if len(equity) else 1.0)).to_numpy()

    peak = np.maximum.accumulate(path) if path.size else np.array([1.0])
    mdd = float((1.0 - path / peak).max()) if path.size else 0.0
    ulcer = _ulcer_index(path)
    n_days = max(len(path), 1)
    cagr = float(path[-1] ** (ANNUAL_DAYS / n_days) - 1.0) if path.size else 0.0
    ruonia_path = float((1.0 + ruonia).prod())
    ruonia_cagr = float(ruonia_path ** (ANNUAL_DAYS / n_days) - 1.0)
    excess = (net - ruonia).to_numpy()

    downside = excess[excess < 0]
    sortino = (float(excess.mean() / downside.std(ddof=1) * np.sqrt(ANNUAL_DAYS))
               if downside.size > 2 and float(downside.std(ddof=1)) > 1e-12 else float("nan"))

    return {
        "net": net,
        "equity": equity,
        "net_pnl": float(path[-1] - 1.0) if path.size else 0.0,
        "cagr": cagr,
        "ruonia_cagr": ruonia_cagr,
        "ulcer": ulcer,
        "martin": float((cagr - ruonia_cagr) / max(ulcer, _UI_FLOOR)),
        "sharpe": float(sharpe_from_returns(excess)),
        "sortino": sortino,
        "calmar": float(calmar_from_path(path)),
        "max_drawdown": mdd,
        "turnover_ann": float(traded_notional / n_days * ANNUAL_DAYS),
        "swaps": int(swaps_total),
        "fees_total": float(fees_total),
        "days": int(len(dates)),
        "mean_n_held": float(np.mean(held_path)) if held_path else 0.0,
    }
