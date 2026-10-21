#!/usr/bin/env python
"""Стадия finale: равновзвешенный лонг-шорт портфель на альфах, допущенных стадией 2. Метрики и график для кванта.

Это та же стратегия, что deliverables/2026-10-19_finale/run.py (вариант finale), но на входе не
зашитый набор medium53, а альфы этого прогона:
  1. альфы: допущенные стадией 2 (experiments/exp_N/selection_no_cluster.json), значения
     считаются из их кода на панели прогона; знак альфы — знак её среднего дневного IC на трейне;
  2. ежемесячный отбор альф по ICIR раз в месяц: окно 36 мес. + подтверждение 6 мес., не меньше 8 положительных
     кварталов из 12, ранжирование по ICIR, жадно с |corr| ≤ 0.8, до 10 альф;
  3. скор: среднее центрированных рангов выбранных альф;
  4. равновзвешенный лонг-шорт портфель: 10 в лонг и 10 в шорт по 5 % капитала, вход по VWAP следующей сессии, заморозка
     неторгуемых, постоянный капитал, сделка не больше доли медианного оборота, комиссия,
     доплата 13 % дивиденда по шорту в экс-дату.
Все числа стратегии берутся из блока strategy конфига (по умолчанию configs/variants/finale.yaml),
набор альф задаёт стадия 2.

Тест 2025+ не читается. Окно VAL 2023–2024 показывается, и каждый показ пишется строкой в
experiments/exp_N/val_views.jsonl: решение «дообучать» по этим числам это выбор на VAL.

Выход: experiments/exp_N/finale/ (metrics.csv, selections.csv, daily_returns.parquet,
finale.png — капитал и просадка без реинвестирования, таблица метрик снизу).

Запускается постобработкой; руками в окружении прогона:
  PYTHONPATH=src:src/alpha_factors_run/exp<N> ALPHA_HELPER_DIR=src/alpha_factors_run/exp<N> \\
    .venv/bin/python scripts/stage_finale.py --exp <N>
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
DEFAULT_CONFIG = ROOT / "configs" / "variants" / "finale.yaml"
for k in ("ALPHA_PARTITION", "ALPHA_HOLDOUT_OK", "ALPHA_CAMPAIGN_TEST"):
    os.environ.pop(k, None)
os.environ["ALPHA_PARTITION"] = "train_val"          # тест не читается

sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from foundation.market_series import ruonia_daily_rate  # noqa: E402
from foundation.panel_loader import load_panel  # noqa: E402
from foundation.splits import SIM_START, TRAIN_END, VAL_START, VAL_END  # noqa: E402
from foundation.universe import liquid_mask  # noqa: E402

FIT_LABEL = f"трейн {SIM_START.year}–{TRAIN_END.year}"
VAL_LABEL = f"VAL {VAL_START.year}–{VAL_END.year}"
WINDOWS = {FIT_LABEL: (str(SIM_START.date()), str(TRAIN_END.date())),
           VAL_LABEL: (str(VAL_START.date()), str(VAL_END.date()))}
for year in range(VAL_START.year, VAL_END.year + 1):
    WINDOWS[str(year)] = (str(max(VAL_START, pd.Timestamp(year, 1, 1)).date()),
                          str(min(VAL_END, pd.Timestamp(year, 12, 31)).date()))


# --- мелкие функции, как в варианте finale (blend.centered_rank, medium53_costs.vwap_gap) ---
def centered_rank(wide: pd.DataFrame) -> pd.DataFrame:
    r = wide.replace([np.inf, -np.inf], np.nan).rank(axis=1, pct=True)
    return r.sub(r.mean(axis=1), axis=0)


def vwap_gap(close: np.ndarray, vwap: np.ndarray) -> np.ndarray:
    with np.errstate(divide="ignore", invalid="ignore"):
        q = close / vwap - 1.0
    return np.where(np.isfinite(q) & (vwap > 0), q, 0.0)


def factor_wide(code: str, panel: pd.DataFrame) -> pd.DataFrame:
    ns: dict = {}
    exec(compile(code, "<factor>", "exec"), ns)  # noqa: S102 - код архивных альф прогона
    F = ns["entrypoint"](panel)
    if isinstance(F, pd.Series):
        F = F.unstack("secid")
    elif isinstance(F, pd.DataFrame) and isinstance(F.index, pd.MultiIndex):
        F = F.iloc[:, 0].unstack("secid")
    return F.astype(float)


def admitted_ids(exp_dir: Path) -> list[str]:
    sel = exp_dir / "selection_no_cluster.json"
    if not sel.is_file():
        return []
    d = json.loads(sel.read_text())
    ids = d.get("admitted") or d.get("library") or []
    return [str(x.get("id") or x.get("short_id")) if isinstance(x, dict) else str(x) for x in ids]


def stats(r: pd.Series, tau: pd.Series, ru: pd.Series) -> dict:
    eq = np.concatenate([[0.0], r.cumsum().to_numpy()])
    inc, mdd = 100 * r.mean() * 252, 100 * float((np.maximum.accumulate(eq) - eq).max())
    sd = r.std(ddof=1)
    return {"доход в год, %": inc, "сверх RUONIA, п.п.": 100 * (r.mean() - ru.mean()) * 252,
            "Sharpe": r.mean() / sd * np.sqrt(252) if sd > 0 else np.nan,
            "MDD, %": -mdd, "Calmar": inc / mdd if mdd > 0 else np.nan,
            "оборот, раз в год": tau.sum() / (len(r) / 252) if len(r) else np.nan}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Равновзвешенный лонг-шорт портфель (вариант finale) на альфах стадии 2")
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--config", default=None, help="конфиг стратегии (блок strategy)")
    a = ap.parse_args(argv)

    exp_dir = EXPERIMENTS / f"exp_{a.exp}"
    out = exp_dir / "finale"
    out.mkdir(parents=True, exist_ok=True)
    for name in ("finale.png", "metrics.csv", "selections.csv", "daily_returns.parquet", "curve_checks.json", "signs.json"):
        (out / name).unlink(missing_ok=True)
    def skipped(reason):
        (out / "status.json").write_text(json.dumps({"status": "skipped", "reason": reason}, ensure_ascii=False, indent=2) + "\n")
        print("finale: " + reason)
        return 0
    (out / "status.json").write_text(json.dumps({"status": "building"}) + "\n")
    ids = admitted_ids(exp_dir)
    if not ids:
        return skipped("Стадия 2 не допустила альф: итоговый портфель не строится")
    cfg_path = Path(a.config) if a.config else (exp_dir / "finale_config.yaml")
    if not cfg_path.exists():
        cfg_path = DEFAULT_CONFIG
    from foundation.strategy_config import load_strategy
    ST = load_strategy(cfg_path)
    SEL, BOOK, COSTS = ST["selection"], ST["book"], ST["costs"]

    # --- данные и значения альф -------------------------------------------------------
    panel = load_panel("train_val")
    ret = panel["ret"].unstack("secid")
    dates, secids = ret.index, ret.columns
    T, NS = len(dates), len(secids)
    listed = liquid_mask(panel).reindex(index=dates, columns=secids, fill_value=False)

    def wide(col):
        return panel[col].unstack("secid").reindex(index=dates, columns=secids)

    close, vwap = wide("close"), wide("vwap")
    adj = (vwap / close).where((vwap > 0) & (close > 0))
    fwd = ((1 + ret.shift(-2)) * adj.shift(-2) / adj.shift(-1) - 1).where(listed)   # VWAP[t+1] → VWAP[t+2]

    raw, failed = {}, []
    for fid in ids:
        code_p = exp_dir / "all_elites" / fid / "strategy.py"
        try:
            raw[fid] = factor_wide(code_p.read_text(), panel).reindex(index=dates, columns=secids).where(listed)
        except Exception as e:  # noqa: BLE001 - альфа, упавшая на панели, просто не участвует
            failed.append((fid, f"{type(e).__name__}: {e}"[:120]))
    FIDS = list(raw)
    if not FIDS:
        print(f"finale: ни одна из {len(ids)} допущенных альф не посчиталась на панели: {failed[:3]}")
        return 1
    NF, FIX = len(FIDS), {f: i for i, f in enumerate(FIDS)}
    MIN_IC_N, MIN_CORR_N = SEL["min_ic_names"], SEL["min_corr_names"]

    def daily_ic(x: pd.DataFrame) -> pd.Series:
        m = x.notna() & np.isfinite(fwd)
        rx, ry = x.where(m).rank(axis=1), fwd.where(m).rank(axis=1)
        rx, ry = rx.sub(rx.mean(axis=1), axis=0), ry.sub(ry.mean(axis=1), axis=0)
        ic = (rx * ry).sum(axis=1) / np.sqrt((rx ** 2).sum(axis=1) * (ry ** 2).sum(axis=1))
        return ic.where(m.sum(axis=1) >= MIN_IC_N)

    # знак альфы: средний IC на трейне (до TRAIN_END), так фиксирует канон, не VAL
    train_rows = dates <= pd.Timestamp(TRAIN_END)
    signs = {}
    for f in FIDS:
        mu = daily_ic(centered_rank(raw[f]))[train_rows].mean()
        signs[f] = -1.0 if (np.isfinite(mu) and mu < 0) else 1.0
    C = np.full((NF, T, NS), np.nan, dtype=np.float32)
    for f in FIDS:
        C[FIX[f]] = (signs[f] * centered_rank(raw[f])).to_numpy(dtype=np.float32)
    del raw
    IC = np.full((T, NF), np.nan)
    for f in FIDS:
        IC[:, FIX[f]] = daily_ic(pd.DataFrame(C[FIX[f]], index=dates, columns=secids)).to_numpy()

    # --- корреляции альф по месяцам ---------------------------------------------------
    month = dates.to_period("M")
    months = month.unique()
    MI = {mm: k for k, mm in enumerate(months)}
    CS = np.zeros((len(months), NF, NF))
    CN = np.zeros((len(months), NF, NF))
    for t in range(T):
        X = C[:, t, :].astype(float)
        M = np.isfinite(X)
        A = np.where(M, X, 0.0)
        n = M.astype(float) @ M.T.astype(float)
        P = (A ** 2) @ M.T.astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            r = (A @ A.T) / np.sqrt(P * P.T)
        ok = (n >= MIN_CORR_N) & np.isfinite(r)
        k = MI[month[t]]
        CS[k] += np.where(ok, r, 0.0)
        CN[k] += ok

    # --- ежемесячный отбор альф по ICIR ---------------------------------------------------------
    TRAIN_M, CONF_M, BLOCK_M = SEL["train_months"], SEL["confirm_months"], SEL["block_months"]
    MIN_BLOCKS, CORR_MAX, N_ALPHAS = SEL["min_positive_blocks"], SEL["corr_max"], SEL["n_alphas"]
    end_of_ret = pd.DatetimeIndex(pd.Series(dates).shift(-2))

    def ic_mask(lo, hi):
        return np.asarray((dates >= lo) & (dates < hi) & (end_of_ret < hi))

    refits = [d for d in pd.date_range(dates[0].to_period("M").to_timestamp(), dates[-1], freq="MS")
              if d - pd.DateOffset(months=TRAIN_M + CONF_M) >= dates[0]]
    if not refits:
        return skipped("Недостаточно истории для окна обучения и подтверждения")
    selections, monthly = [], {}
    for d in refits:
        t0, t1 = d - pd.DateOffset(months=TRAIN_M + CONF_M), d - pd.DateOffset(months=CONF_M)
        mtr, mcf = ic_mask(t0, t1), ic_mask(t1, d)
        blocks = [ic_mask(t0 + pd.DateOffset(months=BLOCK_M * b), t0 + pd.DateOffset(months=BLOCK_M * (b + 1)))
                  for b in range(TRAIN_M // BLOCK_M)]
        mk = [MI[p] for p in pd.period_range(t0, t1 - pd.Timedelta(days=1), freq="M") if p in MI]
        corr = np.abs(CS[mk].sum(axis=0) / np.maximum(CN[mk].sum(axis=0), 1))
        with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)   # пустые окна дают nanmean пустого среза
            ictr, iccf = IC[mtr], IC[mcf]
            mean_tr, mean_cf = np.nanmean(ictr, axis=0), np.nanmean(iccf, axis=0)
            pos_blocks = np.sum([np.nanmean(IC[b], axis=0) > 0 for b in blocks], axis=0)
            icir = mean_tr / np.nanstd(ictr, axis=0, ddof=1)
        passed = (mean_tr > 0) & (mean_cf > 0) & (pos_blocks >= MIN_BLOCKS) & np.isfinite(icir)
        chosen: list[int] = []
        for j in np.argsort(-np.where(passed, icir, -np.inf)):
            if not passed[j]:
                break
            if all(corr[j, h] <= CORR_MAX for h in chosen):
                chosen.append(int(j))
        monthly[d] = [FIDS[g] for g in chosen]
        selections.append({"refit": d.date(), "прошли фильтр": int(passed.sum()), "выбрано": min(len(chosen), N_ALPHAS),
                           "список": " ".join(FIDS[g] for g in chosen[:N_ALPHAS])})

    # --- скор, книга, симуляция -------------------------------------------------------
    R = np.nan_to_num(ret.to_numpy(dtype=float))
    gap = vwap_gap(close.to_numpy(dtype=float), vwap.to_numpy(dtype=float))
    vw = vwap.to_numpy(dtype=float)
    value = wide("value")
    tradable = np.isfinite(vw) & (vw > 0) & (np.nan_to_num(value.to_numpy(dtype=float)) > 0)
    priced = np.isfinite(close.to_numpy(dtype=float))
    rows_sim = np.asarray(dates >= max(pd.Timestamp(ST["sim_start"]), SIM_START))
    rows_sim[0] = False
    univ = listed.to_numpy(dtype=bool)
    rate = ruonia_daily_rate(panel).reindex(dates).fillna(0.0)
    K, SIDE_W = BOOK["k_per_side"], BOOK["side_weight"]
    FEE, PART, CAP, TAX_GAP = COSTS["fee"], COSTS["participation"], float(ST["capital_rub"]), COSTS["short_div_tax_gap"]
    adv = value.rolling(COSTS["adv_window"], min_periods=min(10, COSTS["adv_window"])).median().shift(1).to_numpy(dtype=float)
    DY = np.nan_to_num((wide("dividend") / close).to_numpy(dtype=float))

    def score(lists: dict, n: int | None) -> np.ndarray:
        S = np.full((T, NS), np.nan)
        trade_day = pd.DatetimeIndex(list(dates[1:]) + [dates[-1] + pd.Timedelta(days=1)])
        ref = pd.Series(sorted(lists))
        k = np.searchsorted(ref.to_numpy(), trade_day.to_numpy(), side="right") - 1
        for j in np.unique(k[k >= 0]):
            lst = lists[ref[j]] if n is None else lists[ref[j]][:n]
            if not lst:
                continue
            rows = np.flatnonzero(k == j)
            X = C[[FIX[f] for f in lst]][:, rows, :].astype(float)
            voted = np.isfinite(X).any(axis=0)
            S[rows] = np.where(voted, np.nansum(X, axis=0) / len(lst), np.nan)
        return S

    def target_weights(S: np.ndarray) -> np.ndarray:
        W = np.zeros_like(R)
        budget = K * SIDE_W
        for t in np.flatnonzero(rows_sim):
            prev = W[t - 1]
            eq = 1.0 + float((prev * R[t]).sum())
            drift = prev * (1.0 + R[t]) / eq if abs(eq) > 1e-9 else prev
            frozen = (prev != 0) & priced[t] & ~tradable[t]
            fl, fs = frozen & (drift > 0), frozen & (drift < 0)
            nl, ns = K - int(fl.sum()), K - int(fs.sum())
            s = np.where(univ[t - 1] & np.isfinite(S[t - 1]) & tradable[t] & ~frozen, S[t - 1], np.nan)
            ok = np.flatnonzero(np.isfinite(s))
            if len(ok) < nl + ns:
                W[t] = drift
                continue
            order = ok[np.argsort(s[ok], kind="stable")]
            w = np.where(frozen, drift, 0.0)
            if nl > 0:
                w[order[-nl:]] = (budget - drift[fl].sum()) / nl
            if ns > 0:
                w[order[:ns]] = -(budget + drift[fs].sum()) / ns
            W[t] = w
        return W

    def simulate(W: np.ndarray) -> pd.DataFrame:
        h = np.zeros(W.shape[1])
        rows = []
        for t in np.flatnonzero(rows_sim):
            pnl = float((h * R[t]).sum())
            sdiv = TAX_GAP * float((np.clip(-h, 0, None) * DY[t]).sum())
            h = h * (1.0 + R[t])
            q = CAP * W[t] - h
            lim = np.where(tradable[t], PART * np.nan_to_num(adv[t], nan=0.0), 0.0)
            lim = np.where(~priced[t], np.inf, lim)
            qc = np.clip(q, -lim, lim)
            h = h + qc
            pnl += float((qc * gap[t]).sum()) - FEE * float(np.abs(qc).sum()) - sdiv
            rows.append((dates[t], pnl / CAP, np.abs(qc).sum() / CAP))
        return pd.DataFrame(rows, columns=["date", "r", "tau"]).set_index("date")

    sig = {f"ежемесячный отбор альф по ICIR, до {N_ALPHAS} из {NF}": score(monthly, N_ALPHAS),
           f"все {NF} допущенных, без отбора": score({refits[0]: FIDS}, None)}
    curves, rows = {}, []
    for name, S in sig.items():
        x = simulate(target_weights(S))
        if x.empty or not (x["tau"] > 0).any():
            print(f"finale: {name}: нет исполненных сделок; пустая кривая исключена")
            continue
        curves[name] = x
        for wn, (lo, hi) in WINDOWS.items():
            xx = x.loc[lo:hi]
            rows.append({"сигнал": name, "окно": wn, **stats(xx["r"], xx["tau"], rate.loc[lo:hi])})
    if not curves:
        return skipped("Нет исполненных сделок ни в одной стратегии")
    res = pd.DataFrame(rows)

    from foundation.curve_checks import check_curve
    diagnostics = {name: check_curve(x["r"], reinvest=False) for name, x in curves.items()}
    out.mkdir(parents=True, exist_ok=True)
    (out / "curve_checks.json").write_text(json.dumps(diagnostics, indent=2, ensure_ascii=False) + "\n")
    (out / "strategy.yaml").write_text(yaml.safe_dump(ST, allow_unicode=True, sort_keys=False))
    res.to_csv(out / "metrics.csv", index=False)
    pd.DataFrame(selections).to_csv(out / "selections.csv", index=False)
    pd.DataFrame({k: v["r"] for k, v in curves.items()} | {"RUONIA": rate.loc[curves[next(iter(curves))].index]}
                 ).to_parquet(out / "daily_returns.parquet")
    (out / "signs.json").write_text(json.dumps({"signs": signs, "failed": failed, "config": str(cfg_path)},
                                               indent=2, ensure_ascii=False))
    _plot(curves, rate, res, out / "finale.png", a.exp, ST, NF)
    with (exp_dir / "val_views.jsonl").open("a") as fh:
        fh.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "consumer": "stage_finale",
                             "window": f"{VAL_START.date()}:{VAL_END.date()}", "n_alphas": NF}, ensure_ascii=False) + "\n")
    with pd.option_context("display.width", 200, "display.max_columns", 12):
        print(res.set_index(["сигнал", "окно"]).round(2).to_string())
    if failed:
        print(f"finale: {len(failed)} альф не посчитались на панели и пропущены: {failed[:3]}")
    (out / "status.json").write_text(json.dumps({"status": "ok", "curves": list(curves)}, ensure_ascii=False, indent=2) + "\n")
    print(f"finale: {out}")
    return 0


def _plot(curves: dict, rate: pd.Series, res: pd.DataFrame, path: Path, exp: int, ST: dict, nf: int) -> None:
    """Капитал и просадка без реинвестирования, таблица метрик снизу (общая временная шкала)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(12.5, 9.2))
    gs = fig.add_gridspec(3, 1, height_ratios=[2.6, 1.0, 1.25], hspace=0.08)
    a1, a2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    colors = ["#d35e3c", "#3a70b8"]
    idx = None
    for (name, x), c in zip(curves.items(), colors):
        eq = 1 + x["r"].cumsum()
        idx = eq.index
        a1.plot(eq.index, eq, color=c, lw=1.4, label=name)
        a2.plot(eq.index, 100 * (eq - np.maximum(eq.cummax(), 1.0)), color=c, lw=1.0)
    ru = 1 + rate.loc[idx].cumsum()
    a1.plot(ru.index, ru, color="black", ls="--", lw=1.4, label="RUONIA")
    for ax in (a1, a2):
        ax.grid(alpha=0.25)
        ax.axvline(VAL_START, color="0.55", lw=0.8, ls=":")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    a1.set_xticklabels([])
    a1.text(VAL_START + pd.Timedelta(days=19), 0.98, "VAL", color="0.4", transform=a1.get_xaxis_transform(), va="top")
    cost = ST["costs"]
    a1.set_title(f"exp_{exp}: равновзвешенный лонг-шорт портфель на {nf} альфах стадии 2. Лонг {ST['book']['k_per_side']} / шорт {ST['book']['k_per_side']}, "
                 f"{float(ST['capital_rub']) / 1e6:g} млн, {cost['fee'] * 1e4:g} б.п., сделка ≤ "
                 f"{cost['participation'] * 100:g} % оборота, без реинвестирования", loc="left", fontsize=10.5)
    a1.set_ylabel("Капитал / начальный")
    a2.set_ylabel("Просадка, % начального капитала")
    a2.set_xlabel("Дата торговой сессии (Europe/Moscow)")
    a1.legend(loc="upper left", frameon=False, fontsize=9)
    ta = fig.add_subplot(gs[2])
    ta.axis("off")
    cols = ["доход в год, %", "сверх RUONIA, п.п.", "Sharpe", "MDD, %", "Calmar", "оборот, раз в год"]
    show = res[res["окно"].isin([FIT_LABEL, VAL_LABEL])]
    cell = [[r["сигнал"], r["окно"]] + [f"{r[c]:.2f}" for c in cols] for _, r in show.iterrows()]
    tb = ta.table(cellText=cell, colLabels=["сигнал", "окно"] + cols, loc="center", cellLoc="center")
    tb.auto_set_font_size(False)
    tb.set_fontsize(8.5)
    tb.scale(1, 1.35)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    sys.exit(main())
