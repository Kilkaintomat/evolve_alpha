#!/usr/bin/env python
"""Данные для поясняющих фигур отчёта docs/holdout26_b2_k3n2_src.

Готовит маленькие CSV, из которых holdout26_b2_k3n2_explain_figs.py строит
схемы: дневные ранги композита в живой вселенной, очищенные от беты
форвардные доходности, средние доходности корзин по рангу сигнала (FIT
2014--2022 и окно 2026), дневной спред «тройка сверху минус тройка снизу».

Контур тот же, что в holdout26_b2_trades.py: панель
data/panel_holdout_202603_202607, композит composite_p21fit.parquet (знаки с
FIT 2014--2022), вселенная liquid_mask, беты shrink_beta. Сверка рангов с
trades.csv обязательна: расхождение останавливает скрипт.

Выходы в experiments/holdout26_b2/trades_2026/explain/:
  ranks_2026.csv       дневной ранг композита (1 = максимум сигнала), 12.2025--07.2026
  n_live_2026.csv      число торгуемых бумаг в день
  buckets.csv          средняя форвардная очищенная доходность корзин по рангу
  spread_2026.csv      дневная разность средних доходностей троек и её накопление
  scatter_fit.csv      сигнал и форвардная очищенная доходность, срез дней FIT

Запуск (правило проекта: через tmux):
    PYTHONPATH=src .venv/bin/python scripts/holdout26_b2_k3n2_explain_prep.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PANEL_DIR = ROOT / "data" / "panel_holdout_202603_202607"
SWEEP_DIR = ROOT / "experiments" / "holdout26_b2" / "sweep_fit" / "exp_22"
OUT_DIR = ROOT / "experiments" / "holdout26_b2" / "trades_2026" / "explain"
EXP = 22
SIM_STOP = "2026-07-31"
RANKS_START = "2025-12-01"
W2026 = ("2026-01-01", "2026-07-31")
FIT = ("2014-01-01", "2022-12-30")


def _bootstrap_env() -> None:
    meta = json.loads((ROOT / "experiments" / f"exp_{EXP}" / "run_meta.json").read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ[key] = str(val)
    if meta.get("fitness_book"):
        os.environ["ALPHA_FITNESS_BOOK"] = str(meta["fitness_book"])
    contract = meta.get("contract_dir")
    if contract and Path(contract).is_dir():
        os.environ["ALPHA_HELPER_DIR"] = contract
    os.environ["ALPHA_PANEL_DIR"] = str(PANEL_DIR)
    os.environ["ALPHA_PARTITION"] = "test"


def main() -> None:
    _bootstrap_env()
    sys.path.insert(0, str(ROOT / "src"))

    import numpy as np
    import pandas as pd
    from foundation.holdout_lock import require_unlocked
    from foundation.market_series import market_return
    from foundation.panel_loader import load_panel
    from foundation.universe import liquid_mask
    from factor_portfolio.beta_neutral import shrink_beta

    require_unlocked(EXP)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    panel = load_panel("train_val_test")
    panel = panel[panel.index.get_level_values("begin") <= pd.Timestamp(SIM_STOP)]
    comp = pd.read_parquet(SWEEP_DIR / "composite_p21fit.parquet")
    comp.index = pd.to_datetime(comp.index)

    ret_w = panel["ret"].unstack("secid")
    mkt = market_return(panel).reindex(ret_w.index).fillna(0.0)
    universe = liquid_mask(panel).reindex(index=ret_w.index, columns=ret_w.columns,
                                          fill_value=False)
    factor = comp.reindex(index=ret_w.index, columns=ret_w.columns).where(universe)
    beta = shrink_beta(ret_w, mkt).where(universe)
    print("панель", ret_w.shape, "композит в живой вселенной",
          int(factor.notna().sum(axis=1).median()), "бумаг в день", flush=True)

    # --- дневные ранги, 1 = максимум сигнала ------------------------------
    # Кандидат бара: жив сигнал дня d И оценка беты бара исполнения d+1
    # (в simulate_beta_neutral ранжируются только такие бумаги).
    beta_exec = beta.shift(-1)
    beta_exec.iloc[-1] = 1.0  # последний бар: живость только по сигналу
    factor = factor.where(beta_exec.notna())
    ranks = factor.rank(axis=1, ascending=False)
    n_live = factor.notna().sum(axis=1)

    # сверка с trades.csv
    tr = pd.read_csv(ROOT / "experiments" / "holdout26_b2" / "trades_2026" / "trades.csv",
                     parse_dates=["signal_date_entry"])
    bad = 0
    for t in tr.itertuples():
        d = t.signal_date_entry
        if d not in ranks.index or t.ticker not in ranks.columns:
            continue
        r = ranks.loc[d, t.ticker]
        if pd.isna(r) or abs(float(r) - float(t.comp_rank_entry)) > 0.5:
            bad += 1
            print("расхождение ранга:", t.ticker, d.date(), r, t.comp_rank_entry)
    if bad:
        raise SystemExit(f"ранги не сходятся с trades.csv: {bad} расхождений, стоп")
    print("ранги сверены с trades.csv: расхождений нет", flush=True)

    ranks.loc[RANKS_START:].to_csv(OUT_DIR / "ranks_2026.csv")
    n_live.loc[RANKS_START:].rename("n_live").to_csv(OUT_DIR / "n_live_2026.csv")

    # --- форвардная очищенная от беты доходность --------------------------
    # Сигнал вечера дня d; вход по закрытию d+1; первая доходность позиции
    # это движение close(d+1)->close(d+2), в ret_w это строка d+2.
    resid = ret_w - beta * pd.DataFrame(
        np.outer(mkt.to_numpy(), np.ones(ret_w.shape[1])),
        index=ret_w.index, columns=ret_w.columns)
    resid_fwd = resid.shift(-2).where(factor.notna())

    def _bucket_means(lo: str, hi: str) -> dict[str, float]:
        rk = ranks.loc[lo:hi]
        rf = resid_fwd.loc[lo:hi]
        nl = n_live.loc[lo:hi]
        out: dict[str, list[float]] = {k: [] for k in
                                       ("top3", "r4_10", "middle", "b4_10", "bottom3")}
        for d in rk.index:
            r = rk.loc[d]
            f = rf.loc[d]
            n = nl.loc[d]
            if n < 20 or f.isna().all():
                continue
            grp = {
                "top3": r <= 3,
                "r4_10": (r >= 4) & (r <= 10),
                "middle": (r > 10) & (r < n - 9),
                "b4_10": (r >= n - 9) & (r <= n - 3),
                "bottom3": r > n - 3,
            }
            for k, m in grp.items():
                v = f[m].dropna()
                if len(v):
                    out[k].append(float(v.mean()))
        return {k: float(np.mean(v)) * 1e4 for k, v in out.items()}  # б.п. в день

    rows = []
    for name, (lo, hi) in (("FIT 2014-2022", FIT), ("2026", W2026)):
        m = _bucket_means(lo, hi)
        m["window"] = name
        rows.append(m)
    pd.DataFrame(rows).set_index("window").to_csv(OUT_DIR / "buckets.csv")
    print("корзины:", rows, flush=True)

    # --- дневной спред троек в окне 2026 ----------------------------------
    lo, hi = W2026
    rec = []
    for d in ranks.loc[lo:hi].index:
        r = ranks.loc[d]
        f = resid_fwd.loc[d]
        n = n_live.loc[d]
        top = f[r <= 3].dropna()
        bot = f[r > n - 3].dropna()
        if len(top) and len(bot):
            rec.append((d, float(top.mean()), float(bot.mean())))
    sp = pd.DataFrame(rec, columns=["date", "top3", "bottom3"]).set_index("date")
    sp["spread"] = (sp["top3"] - sp["bottom3"]) / 2.0
    sp["spread_cum"] = sp["spread"].cumsum()
    sp.to_csv(OUT_DIR / "spread_2026.csv")
    print("спред 2026: сумма", round(float(sp["spread"].sum()) * 100, 2),
          "% (аритм., до издержек)", flush=True)

    # --- срез для диаграммы рассеяния: FIT, каждый 5-й день ----------------
    lo, hi = FIT
    rk = ranks.loc[lo:hi:5]
    rf = resid_fwd.loc[lo:hi:5]
    fa = factor.loc[lo:hi:5]
    rec2 = []
    for d in rk.index:
        f = rf.loc[d].dropna()
        for tk, v in f.items():
            s = fa.loc[d, tk]
            r = rk.loc[d, tk]
            if pd.notna(s) and pd.notna(r):
                rec2.append((d, tk, float(s), float(r), float(v)))
    pd.DataFrame(rec2, columns=["date", "ticker", "signal", "rank", "resid_fwd"]) \
        .to_csv(OUT_DIR / "scatter_fit.csv", index=False)
    print("wrote", OUT_DIR, flush=True)


if __name__ == "__main__":
    main()
