"""Publish the selected signal blend using the native B2 book and its closing weights."""
import json
import os

import numpy as np
import pandas as pd

from factor_portfolio import beta_neutral
from foundation.annualization import ANNUAL_BARS
from foundation.costs import COST_LABELS, report_costs
from foundation.trading_calendar import metric_observations


def window_metrics(daily, turnover, capital):
    returns = daily["b2_return"]
    observed = metric_observations(returns)
    sd = observed.std(ddof=1)
    nav = (1 + returns).cumprod()
    pnl = daily["r"].sum() * capital
    volume = daily["tau"].sum() * capital
    return {
        "P&L, ₽": pnl,
        "Sharpe": np.sqrt(ANNUAL_BARS) * observed.mean() / sd if len(observed) > 2 and sd > 1e-12 else np.nan,
        "B2 NAV return, %": 100 * (nav.iloc[-1] - 1),
        "B2 NAV drawdown, %": 100 * (1 - nav / nav.cummax().clip(lower=1)).max(),
        "Оборот, ₽": volume,
        "оборот, раз в год": turnover.loc[daily.index].mean() * ANNUAL_BARS,
        "P&L/оборот, б.п.": 10000 * pnl / volume if volume else np.nan,
        "комиссия, ₽": daily["commission"].sum(),
    }


def publish(out, signal, panel, *, label, strategy, windows, rate, signs, selections, observation):
    capital = float(strategy["capital_rub"])
    rows, paths, journals, window_bars = [], {}, {}, []
    protocol = dict(
        implementation="factor_portfolio.beta_neutral.simulate_beta_neutral",
        top_k=beta_neutral.TOP_K, n_drop=beta_neutral.N_DROP, cap=beta_neutral.CAP,
        cap_mode="scale", fee=beta_neutral.FEE, borrow_rate_annual=0, spread_bps=0,
    )
    if os.environ.get("ALPHA_TURNOVER_PENALTY"):
        protocol["turnover_penalty"] = float(os.environ["ALPHA_TURNOVER_PENALTY"])
    for mode in report_costs():
        result = beta_neutral.simulate_beta_neutral(
            signal, panel, sim_start=strategy["sim_start"], cost_mode=mode,
        )
        returns = result.net
        turnover = result.turnover
        if returns.empty or not turnover.gt(0).any():
            continue
        if not np.isfinite(returns).all() or (returns <= -1).any():
            raise ValueError("B2 cannot compound non-finite returns or a loss of the entire NAV")
        equity = capital * (1 + returns).cumprod()
        previous_nav = equity.shift(1, fill_value=capital)
        traded = turnover * previous_nav
        values = result.weights.loc[returns.index].mul(equity, axis=0)
        # The report's r and tau are currency flows divided by initial capital.
        daily = pd.DataFrame(dict(
            equity=equity, cash=equity - values.sum(axis=1),
            r=returns * previous_nav / capital, tau=traded / capital, b2_return=returns,
            commission=traded * result.metrics["fee"], spread=0.0, borrow=0.0,
        ))
        positions = values.where(values.ne(0)).stack().rename("value")
        positions.index.names = ["date", "secid"]
        journal = f"portfolio_1_{mode}"
        folder = out / journal
        folder.mkdir(exist_ok=True)
        daily.to_parquet(folder / "daily.parquet")
        positions.reset_index().to_parquet(folder / "positions.parquet", index=False)
        entity = f"B2 — {label} · {COST_LABELS[mode]}"
        journals[entity] = journal
        paths[entity] = daily["r"]
        for role, (lo, hi) in windows.items():
            segment = daily.loc[str(lo.date()):str(hi.date())]
            if segment.empty:
                continue
            rows.append({
                "сигнал": entity, "окно": "IS" if role == "train" else role.upper(), "cost_mode": mode,
                **window_metrics(segment, turnover, capital),
            })
            if len(journals) == 1:
                window_bars.append(pd.DataFrame(dict(role=role, bar=segment.index)))
    status = dict(execution_book="b2", b2=protocol, selection_mode=strategy["selection"]["mode"],
                  observed_oos=observation)
    if journals and rows:
        pd.DataFrame(rows).to_csv(out / "metrics.csv", index=False)
        pd.concat(window_bars).to_csv(out / "window_bars.csv", index=False)
        benchmark_rate = rate.reindex(next(iter(paths.values())).index)
        benchmark_nav = (1 + benchmark_rate).cumprod()
        paths["RUONIA"] = benchmark_rate * benchmark_nav.shift(1, fill_value=1)
        pd.DataFrame(paths).to_parquet(out / "daily_returns.parquet")
        pd.DataFrame(selections).to_csv(out / "selections.csv", index=False)
        (out / "journals.json").write_text(json.dumps(journals, ensure_ascii=False), encoding="utf-8")
        (out / "signs.json").write_text(json.dumps({"signs": signs}), encoding="utf-8")
        status["status"] = "ok"
    else:
        status.update(status="skipped", reason="B2: нет сделок или общих баров с окнами оценки")
    (out / "status.json").write_text(json.dumps(status, ensure_ascii=False), encoding="utf-8")
    return 0
