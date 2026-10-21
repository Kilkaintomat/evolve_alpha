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
- dividends enter once through the total-return ``panel["ret"]`` series
  (build_panel: (P* + 0.87*div)/P*_prev - 1), reinvested in-name; there is NO
  separate cash credit -- a prior version added 0.87*div to cash on top of the
  total-return move, double-counting the dividend (fixed 2026-07-23);
- T+1 close fills, tz_sim convention: the score of bar tau trades at the close
  of bar tau+1, so the first return earned by the new position is tau+1 -> tau+2.

The simulator is deliberately independent from TZPortfolioSim: tz_sim.py stays
byte-identical for the exp11/12 contour.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from foundation.annualization import ANNUAL_BARS
from foundation.market_series import ruonia_daily_rate
from foundation.scoring import calmar_from_path, sharpe_from_returns
from foundation.universe import apply_universe, position_cap

ANNUAL_DAYS = ANNUAL_BARS
_UI_FLOOR = 1e-3  # Ulcer floor: a near-zero-drawdown path would explode the ratio


def _ulcer_index(path: np.ndarray) -> float:
    """Ulcer Index in return fractions: sqrt(mean(drawdown^2)) over the path."""
    if path.size == 0:
        return 0.0
    peak = np.maximum.accumulate(np.r_[1.0, path])[1:]
    dd = path / peak - 1.0  # <= 0
    return float(np.sqrt(np.mean(dd * dd)))


def simulate_topk_dropout(
    factor: pd.DataFrame,
    panel: pd.DataFrame,
    *,
    k: int = 10,
    n_drop: int = 1,
    fee: float = 3e-4,
    sim_start: str | pd.Timestamp | None = None,
    cost_mode: str | None = None,
) -> dict[str, object]:
    """Run the long-only top-k/drop-n book of ``factor`` over ``panel``.

    ``factor`` is wide (begin x secid, higher = better). Returns a dict with the
    daily net-return series ("net"), the equity path ("equity") and the metric
    card (net_pnl fraction, cagr, ulcer, martin over RUONIA, sharpe/sortino on
    the raw book return, mdd, turnover, swaps, fees).
    """
    from foundation.costs import effective_fee
    fee = effective_fee(fee, cost_mode)
    ret_wide = panel["ret"].unstack("secid")  # total return: dividends already embedded
    factor = factor.reindex(index=ret_wide.index, columns=ret_wide.columns)
    # П-23: книга торгует только вселенную оценивания (ликвидность проверяется на каждом
    # баре). Имя вне вселенной получает NaN и перестаёт быть покупаемым: ниже кандидат
    # обязан иметь конечный счёт. На панели без оборота маска вырождается в прежнее
    # членство по наличию доходности.
    factor = apply_universe(factor, panel)

    ruonia = ruonia_daily_rate(panel).reindex(ret_wide.index).fillna(0.0)

    # T+1 close fill: the score traded at close of bar t is the factor of bar t-1
    score_wide = factor.shift(1)
    # Потолок веса имени: min(20%, 5% дневного оборота / капитал). Как и счёт, он берётся
    # с бара t-1, потому что решение принимается по закрытию t-1 и исполняется на t.
    cap_wide = position_cap(panel).reindex(
        index=ret_wide.index, columns=ret_wide.columns).shift(1)

    if sim_start is not None:
        keep = ret_wide.index >= pd.Timestamp(sim_start)
        ret_wide, score_wide = ret_wide.loc[keep], score_wide.loc[keep]
        cap_wide = cap_wide.loc[keep]
        ruonia = ruonia.loc[keep]

    dates = ret_wide.index
    from foundation.splits import evaluation_mask
    active = evaluation_mask(panel).reindex(dates, fill_value=False).to_numpy()
    from foundation.trading_calendar import trading_mask, block_exits, metric_observations
    permitted = trading_mask(dates)
    exit_block = block_exits(active, dates)
    tradeable = ret_wide.notna()
    if "value" in panel:
        tradeable &= panel.value.unstack("secid").reindex_like(ret_wide).gt(0)
    tradeable = tradeable.to_numpy() & permitted[:, None]
    cols = list(ret_wide.columns)
    ret_a = np.nan_to_num(ret_wide.to_numpy(dtype=float), nan=0.0)
    listed = ret_wide.notna().to_numpy()
    score_a = score_wide.to_numpy(dtype=float)
    cap_a = np.nan_to_num(cap_wide.to_numpy(dtype=float), nan=1.0)

    n_assets = len(cols)
    pos = np.zeros(n_assets)  # position values in units of initial capital
    cash = 1.0
    held: set[int] = set()

    equity_path: list[float] = []
    held_path: list[int] = []
    invested_path: list[float] = []   # доля капитала в бумагах на баре (П-2)
    fees_total = 0.0
    swaps_total = 0
    traded_notional = 0.0

    for t in range(len(dates)):
        if not active[t]:
            continue  # book was closed at the previous block's final observable bar
        # 1) total-return price move (dividends already embedded in ret) accrues
        #    to the standing book
        pos = pos * (1.0 + ret_a[t])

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
        sell = [j for j in sell if tradeable[t, j]]

        n_buy = min(len(sell) + k - len(held_list), len(today))
        buy = [j for j in today if tradeable[t, j]][:n_buy]
        if exit_block[t]:
            if any(not tradeable[t, j] for j in held):
                raise ValueError(f"cannot liquidate an untradeable position at reserved block boundary {dates[t]}")
            sell, buy = list(held), []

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
            equity_now = float(pos.sum() + cash)
            for j in buy:
                # П-23: доля имени в книге не выше min(20%, 5% его дневного оборота /
                # капитал). Неликвидное имя получает меньший размер, остаток остаётся в
                # деньгах, а не переливается в соседнее имя: перелив вернул бы книге
                # ровно тот размер, который ограничение и запрещает.
                room = max(cap_a[t, j] * equity_now - pos[j], 0.0)
                take = min(invest, room)
                if take <= 1e-12:
                    continue
                pos[j] += take
                cash -= take * (1.0 + fee)
                fees_total += take * fee
                traded_notional += take
                held.add(j)

        equity_path.append(float(pos.sum() + cash))
        held_path.append(len(held))
        invested_path.append(float(pos.sum()) / max(float(pos.sum() + cash), 1e-12))

    dates = dates[active]
    ruonia = ruonia.reindex(dates)
    equity = pd.Series(equity_path, index=dates, name="equity")
    net = equity.pct_change().fillna(equity.iloc[0] - 1.0 if len(equity) else 0.0)
    # Initial capital is 1 BEFORE the first trade. Dividing by the first observed
    # equity would erase the first day's entry commission on sliced simulations.
    path = equity.to_numpy()

    peak = np.maximum.accumulate(np.r_[1.0, path])[1:] if path.size else np.array([1.0])
    mdd = float((1.0 - path / peak).max()) if path.size else 0.0
    ulcer = _ulcer_index(path)
    n_days = max(len(path), 1)
    cagr = float(path[-1] ** (ANNUAL_DAYS / n_days) - 1.0) if path.size else 0.0
    ruonia_path = float((1.0 + ruonia).prod())
    ruonia_cagr = float(ruonia_path ** (ANNUAL_DAYS / n_days) - 1.0)

    # Sharpe и Sortino по сырой доходности книги (решение 2026-07-30): вычет ставки
    # на книге, которая часть времени стоит в деньгах, измерял ставку, а не отбор.
    # Martin ниже ставку вычитает и дальше: без этого величина перестаёт быть Martin
    # ratio, и это же оценка f5_martin, по которой отбирались exp_25 и exp_27.
    raw = metric_observations(net).to_numpy()
    downside = raw[raw < 0]
    sortino = (float(raw.mean() / downside.std(ddof=1) * np.sqrt(ANNUAL_DAYS))
               if downside.size > 2 and float(downside.std(ddof=1)) > 1e-12 else float("nan"))

    return {
        "net": net,
        "equity": equity,
        # Доля капитала в бумагах на каждом баре. Нужна селекционному ряду (П-2):
        # вклад отбора это дневная доходность книги за вычетом invested * рыночной
        # доходности, то есть путь книги, очищенный от общей для всех кандидатов беты.
        "invested": pd.Series(invested_path, index=dates, name="invested"),
        "net_pnl": float(path[-1] - 1.0) if path.size else 0.0,
        "cagr": cagr,
        "ruonia_cagr": ruonia_cagr,
        "ulcer": ulcer,
        "martin": float((cagr - ruonia_cagr) / max(ulcer, _UI_FLOOR)),
        "sharpe": float(sharpe_from_returns(raw)),
        "sortino": sortino,
        "calmar": float(calmar_from_path(path)),
        "max_drawdown": mdd,
        "turnover_ann": float(traded_notional / n_days * ANNUAL_DAYS),
        "swaps": int(swaps_total),
        "fees_total": float(fees_total),
        "days": int(len(dates)),
        "mean_n_held": float(np.mean(held_path)) if held_path else 0.0,
    }
