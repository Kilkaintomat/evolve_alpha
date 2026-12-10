#!/usr/bin/env python
"""Стадия finale: лонг-шорт портфель на альфах, допущенных стадией 2. Метрики и график для кванта.

Это та же стратегия, что deliverables/2026-10-19_finale/run.py (вариант finale), но на входе не
зашитый набор medium53, а альфы этого прогона:
  1. альфы: допущенные стадией 2 (experiments/exp_N/selection_no_cluster.json), значения
     считаются из их кода на панели прогона; знак альфы — знак её среднего дневного IC на трейне;
  2. ежемесячный отбор альф по ICIR раз в месяц: окно 36 мес. + подтверждение 6 мес., не меньше 8 положительных
     кварталов из 12, ранжирование по ICIR, жадно с |corr| ≤ 0.8, до 10 альф;
  3. скор: среднее центрированных рангов (topk) или нормированных сигналов (linear_raw);
  4. веса: topk по умолчанию, linear_raw по всему доступному срезу. Вход по VWAP следующей сессии, заморозка
     неторгуемых, постоянный капитал, сделка не больше доли медианного оборота, комиссия,
     доплата 13 % дивиденда по шорту в экс-дату.
Все числа стратегии берутся из блока strategy конфига (по умолчанию configs/variants/finale.yaml),
набор альф задаёт стадия 2.

По умолчанию доступны train и VAL. Режим portfolio_oos явно открывает тест для наблюдения. Окно VAL 2023–2024 показывается, и каждый показ пишется строкой в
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
for k in ("ALPHA_PARTITION", "ALPHA_HOLDOUT_OK"):
    os.environ.pop(k, None)
os.environ["ALPHA_PARTITION"] = "train_val"          # тест не читается

sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from foundation.market_series import ruonia_daily_rate  # noqa: E402
from foundation.panel_loader import load_panel  # noqa: E402
from foundation.splits import SIM_START, TRAIN_END, VAL_START, VAL_END, TEST_START, TEST_END  # noqa: E402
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


def drawdown_pct(r: pd.Series) -> pd.Series:
    """Underwater path on the book's fixed reference capital, including the opening zero."""
    cumulative = r.cumsum()
    return 100 * (cumulative - cumulative.cummax().clip(lower=0))


def stats(r: pd.Series, tau: pd.Series, ru: pd.Series) -> dict:
    from foundation.annualization import ANNUAL_BARS
    inc = 100 * r.mean() * ANNUAL_BARS
    mdd = -drawdown_pct(r).min()
    from foundation.trading_calendar import metric_observations
    observed = metric_observations(r)
    sd = observed.std(ddof=1)
    downside = np.sqrt(observed.clip(upper=0).pow(2).mean())
    turnover = tau.sum()
    return {"Sortino": observed.mean() * np.sqrt(ANNUAL_BARS) / downside if downside > 0 else np.nan,
            "P&L/оборот, б.п.": 10000 * r.sum() / turnover if turnover > 0 else np.nan,
            "доход в год, %": inc, "сверх RUONIA, п.п.": 100 * (r.mean() - ru.mean()) * ANNUAL_BARS,
            "Sharpe": observed.mean() / sd * np.sqrt(ANNUAL_BARS) if sd > 0 else np.nan,
            "MDD, %": -mdd, "Calmar": inc / mdd if mdd > 0 else np.nan,
            "оборот, раз в год": tau.sum() / (len(r) / ANNUAL_BARS) if len(r) else np.nan}


def portfolio_panel(exp, observe_oos, *, stage3_published=False):
    if not observe_oos:
        return load_panel("train_val")
    from foundation.holdout_lock import mark_unlocked, unlock_flag_path
    # This observation series consumes the experiment's one-time holdout claim.
    # A later Stage 3 therefore cannot describe the same data as an unseen test.
    note = f"exp_{exp}: repeated OOS observations of the Stage 2 portfolio\n"
    marker = unlock_flag_path(exp)
    dev = load_panel("train_val")
    if dev.index.get_level_values("begin").max().normalize() >= TEST_START:
        raise ValueError("Development panel overlaps OOS; rebuild the dated partitions")
    if stage3_published:
        from foundation.holdout_lock import require_unlocked
        require_unlocked(exp)
    elif not marker.exists():
        mark_unlocked(exp, note)
    if not stage3_published and marker.read_text() != note:
        raise ValueError("Holdout already opened by a different evaluation")
    previous = os.environ.get("ALPHA_PARTITION")
    try:
        os.environ["ALPHA_PARTITION"] = "test"
        test = load_panel("test")
    finally:
        if previous is None:
            os.environ.pop("ALPHA_PARTITION", None)
        else:
            os.environ["ALPHA_PARTITION"] = previous
    dates = test.index.get_level_values("begin").normalize()
    end = min(TEST_END, pd.Timestamp("2026-07-31"))
    test = test.loc[(dates >= TEST_START) & (dates <= end)]
    if test.empty:
        raise ValueError(f"No OOS observations in {TEST_START.date()}..{end.date()}")
    return pd.concat([dev, test])


def main(argv: list[str] | None = None, *, exp_dir=None, factor_codes=None, development_windows=None) -> int:
    ap = argparse.ArgumentParser(description="Итоговый лонг-шорт портфель (вариант finale) на альфах стадии 2")
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--config", default=None, help="конфиг стратегии (блок strategy)")
    ap.add_argument("--final-book", choices=("b2", "vwap"), help="Execution book for the final portfolio")
    a = ap.parse_args(argv)
    # The final-select skill supplies validated admitted code for an isolated replay.
    execution_book = a.final_book or ("b2" if factor_codes is not None and development_windows is None else "vwap")

    exp_dir = exp_dir if exp_dir is not None else EXPERIMENTS / f"exp_{a.exp}"
    out = exp_dir / "finale"
    out.mkdir(parents=True, exist_ok=True)
    for name in ("finale.png", "metrics.csv", "selections.csv", "daily_returns.parquet", "curve_checks.json", "signs.json", "journals.json", "cost_attribution.csv", "component_metrics.csv", "component_evaluator.json", "portfolio_comparisons.json",
                 "initial_pool.png", "initial_pool_admitted.png", "pool_comparison.png", "window_bars.csv"):
        (out / name).unlink(missing_ok=True)
    observed_oos = False
    def skipped(reason):
        (out / "status.json").write_text(json.dumps({"status": "skipped", "reason": reason, "observed_oos": observed_oos}, ensure_ascii=False, indent=2) + "\n")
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
    meta_path = exp_dir / "run_meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.is_file() else {}
    final_publication = factor_codes is None and development_windows is None
    stage3_published = final_publication and (exp_dir / "champion/test_metrics.json").is_file()
    observed_oos = bool(meta.get("portfolio_oos") or stage3_published)
    panel = (portfolio_panel(a.exp, observed_oos, stage3_published=True) if stage3_published
             else portfolio_panel(a.exp, observed_oos))
    if panel.index.get_level_values("begin").max().normalize() > (TEST_END if observed_oos else VAL_END):
        raise ValueError("Rebuild the input panel through the configured study end before evaluating signals")
    import finale_evidence as evidence
    ret = panel["ret"].unstack("secid")
    dates, secids = ret.index, ret.columns
    T, NS = len(dates), len(secids)
    listed = liquid_mask(panel).reindex(index=dates, columns=secids, fill_value=False)

    def wide(col):
        return panel[col].unstack("secid").reindex(index=dates, columns=secids)

    if execution_book == "b2":
        from foundation.eval_protocol import EVAL_PROTOCOL, forward_target
        from foundation.market_series import ic_target
        from foundation.splits import evaluation_mask
        target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
        fwd = forward_target(target, eligible=evaluation_mask(panel)).where(listed)
        target_lag = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    else:
        vwap = wide("vwap")
        fwd = ((vwap.shift(-2) + 0.87 * wide("dividend").shift(-2).fillna(0.0))
               / vwap.shift(-1) - 1).where(listed)  # VWAP[t+1] -> VWAP[t+2], same for daily/hourly

        from foundation.trading_calendar import trading_mask, metric_mask
        can_execute = pd.Series(trading_mask(dates), index=dates).shift(-1, fill_value=False)
        fwd = fwd.where(can_execute & metric_mask(dates), axis=0)

        target_lag = 2

    raw, failed = {}, []
    for fid in ids:
        code_p = exp_dir / "all_elites" / fid / "strategy.py"
        try:
            code = code_p.read_text() if factor_codes is None else factor_codes[fid]
            raw[fid] = factor_wide(code, panel).reindex(index=dates, columns=secids).where(listed)
        except Exception as e:  # noqa: BLE001 - ошибки архивных альф входят в статус стадии
            failed.append((fid, f"{type(e).__name__}: {e}"[:120]))
    FIDS = list(raw)
    if failed:
        reason = f"Не удалось рассчитать все допущенные сигналы: {failed[:3]}"
        (out / "status.json").write_text(json.dumps({"status": "failed", "reason": reason,
                                                     "failed": failed}, ensure_ascii=False, indent=2) + "\n")
        print("finale: " + reason, file=sys.stderr)
        return 1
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
        from foundation.trading_calendar import metric_mask
        return ic.where((m.sum(axis=1) >= MIN_IC_N) & metric_mask(ic.index))

    # знак альфы: средний IC на трейне (до TRAIN_END), так фиксирует канон, не VAL
    target_end = pd.DatetimeIndex(pd.Series(dates).shift(-target_lag))
    train_rows = ((dates.normalize() >= SIM_START) & (dates.normalize() <= TRAIN_END)
                  & (target_end.normalize() <= TRAIN_END))
    from foundation.block_geometry import BlockGeometry
    geometry = BlockGeometry.from_env()
    if geometry.is_cutout:
        visible = ~geometry.hidden(dates)
        train_rows &= visible & target_end.isin(dates[visible])
        for offset in range(1, target_lag):
            train_rows &= pd.Series(visible).shift(-offset, fill_value=False).to_numpy()
    signs = {}
    for f in FIDS:
        mu = daily_ic(centered_rank(raw[f]))[train_rows].mean()
        signs[f] = -1.0 if (np.isfinite(mu) and mu < 0) else 1.0
    C = np.full((NF, T, NS), np.nan, dtype=np.float32)
    for f in FIDS:
        C[FIX[f]] = (signs[f] * centered_rank(raw[f])).to_numpy(dtype=np.float32)
    # Tail Pearson uses ORIGINAL signal values, not centered ranks used for blending.
    corr_values = (np.stack([signs[f] * raw[f].to_numpy() for f in FIDS])
                   if SEL["mode"] == "monthly_top" and SEL["correlation"] == "tails" else C)
    blend_values = C
    if BOOK["weighting"] == "linear_raw":
        from factor_portfolio.vwap_execution import signal_component
        blend_values = np.stack([signs[f] * signal_component(raw[f]).to_numpy() for f in FIDS])
    del raw
    IC = np.full((T, NF), np.nan)
    for f in FIDS:
        IC[:, FIX[f]] = daily_ic(pd.DataFrame(C[FIX[f]], index=dates, columns=secids)).to_numpy()

    N_ALPHAS = SEL["n_alphas"]
    selections, monthly = [], {}
    if SEL["mode"] == "monthly_top":
        from factor_research.signal_correlation import signal_correlations
        # --- корреляции альф по месяцам ---------------------------------------------------
        month = dates.to_period("M")
        months = month.unique()
        MI = {mm: k for k, mm in enumerate(months)}
        CS = np.zeros((len(months), NF, NF))
        CN = np.zeros((len(months), NF, NF))
        from foundation.trading_calendar import metric_mask
        for t in np.flatnonzero(metric_mask(dates)):
            r = signal_correlations(corr_values[:, t, :], mode=SEL["correlation"], k=SEL["tail_k"], min_names=MIN_CORR_N)
            ok = np.isfinite(r)
            k = MI[month[t]]
            CS[k] += np.where(ok, r, 0.0)
            CN[k] += ok

        # --- ежемесячный отбор альф по ICIR ---------------------------------------------------------
        TRAIN_M, CONF_M, BLOCK_M = SEL["train_months"], SEL["confirm_months"], SEL["block_months"]
        MIN_BLOCKS, CORR_MAX, N_ALPHAS = SEL["min_positive_blocks"], SEL["corr_max"], SEL["n_alphas"]
        end_of_ret = pd.DatetimeIndex(pd.Series(dates).shift(-target_lag))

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
            counts = CN[mk].sum(axis=0)
            corr = np.abs(np.divide(CS[mk].sum(axis=0), counts, out=np.ones((NF, NF)), where=counts > 0))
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

    else:
        refits = [max(dates[0], pd.Timestamp(ST["sim_start"]))]
        selections = [{"refit": refits[0], "выбрано": NF, "список": " ".join(FIDS), "mode": "all_admitted"}]

    # --- скор, книга, симуляция -------------------------------------------------------
    from factor_portfolio.vwap_execution import simulate_vwap
    rate = ruonia_daily_rate(panel).reindex(dates).fillna(0.0)
    ST = {**ST, "sim_start": str(max(pd.Timestamp(ST["sim_start"]), SIM_START).date())}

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
            X = blend_values[[FIX[f] for f in lst]][:, rows, :].astype(float)
            voted = np.isfinite(X).any(axis=0)
            S[rows] = np.where(voted, np.nansum(X, axis=0) / len(lst), np.nan)
        return S

    all_label = f"все {NF} допущенных, равные веса сигналов"
    monthly_rule = SEL["mode"] == "monthly_top"
    label = f"ежемесячный отбор альф по ICIR, до {N_ALPHAS} из {NF}" if monthly_rule else all_label
    all_factors = {refits[0]: FIDS}
    combined = score(monthly, N_ALPHAS) if monthly_rule else score(all_factors, None)
    if execution_book == "b2":
        from finale_b2 import publish

        periods = {"train": (SIM_START, TRAIN_END), "val": (VAL_START, VAL_END)}
        if observed_oos:
            periods["oos"] = (TEST_START, TEST_END)
        return publish(out, pd.DataFrame(combined, index=dates, columns=secids), panel,
                       label=label, strategy=ST, windows=periods, rate=rate, signs=signs,
                       selections=selections, observation=observed_oos)
    sig = {label: combined}
    if monthly_rule:
        sig[all_label] = score(all_factors, None)
    from foundation.costs import report_costs, COST_LABELS
    window_bars = {}
    evaluator = evidence.run_evaluator(meta)

    def measured_windows(path, ic, signal=None, fitness_cache=None):
        windows = {label: path.loc[lo:hi].index for label, (lo, hi) in WINDOWS.items()}
        if development_windows:
            windows.update(development_windows(path.index))
        if observed_oos:
            windows["OOS"] = path.loc[str(TEST_START.date()):str(TEST_END.date())].index
        for role, label in (("train", "IS" if "IS" in windows else FIT_LABEL),
                            ("val", "VAL" if "VAL" in windows else VAL_LABEL), ("oos", "OOS")):
            if label in windows and role not in window_bars:
                window_bars[role] = pd.DataFrame({"role": role, "label": label, "bar": windows[label]})
        from foundation.annualization import ANNUAL_BARS
        for label, idx in windows.items():
            sample = path.loc[idx]
            # Keep both forward-target sessions inside the same observed window.
            mask = dates.isin(idx)
            keep = mask & np.r_[mask[1:], False] & target_end.isin(idx)
            values = ic.loc[keep].dropna()
            sd = values.std(ddof=1)
            fitness = None
            if signal is not None and label in (FIT_LABEL, VAL_LABEL, "IS", "VAL", "OOS"):
                if label not in fitness_cache:
                    fitness_cache[label] = evidence.blend_fitness(evaluator, signal, panel, idx)
                fitness = fitness_cache[label]
            yield {"окно": label, "Fitness": fitness, **stats(sample["r"], sample["tau"], rate.reindex(idx)),
                   **evidence.window_diagnostics(sample, rate.reindex(idx), ST["capital_rub"], ANNUAL_BARS),
                   "Средний дневной макс. вес, %": 100 * sample["max_abs_stock_weight"].groupby(idx.normalize()).max().mean(),
                   "Rank IC": values.mean(), "Rank ICIR": values.mean() / sd if sd > 0 else np.nan}

    modes = report_costs()
    curves, rows, stress_rows, journals = {}, [], [], {}
    for number, (portfolio, S) in enumerate(sig.items(), 1):
        signal = pd.DataFrame(S, index=dates, columns=secids)
        portfolio_ic = daily_ic(signal)
        fitness_cache = {}  # The evaluator book is the same across VWAP cost scenarios.
        for mode in modes:
            name = f"{portfolio} · {COST_LABELS[mode]}"
            ledger = simulate_vwap(signal, panel, listed, ST, cost_mode=mode)
            x = ledger["daily"]
            if x.empty or not (x["tau"] > 0).any():
                print(f"finale: {name}: нет исполненных сделок; пустая кривая исключена")
                continue
            x["drawdown_pct_cref"] = drawdown_pct(x["r"])
            curves[name] = x
            journal_dir = out / f"portfolio_{number}_{mode}"
            journal_dir.mkdir(exist_ok=True)
            for kind, frame in ledger.items():
                frame.to_parquet(journal_dir / f"{kind}.parquet")
            journals[name] = journal_dir.name
            scenarios = [(mode, x)]
            if mode == "net":
                scenarios.append(("commission_x2", simulate_vwap(signal, panel, listed, ST,
                                  record=False, fee_multiplier=2.0, cost_mode="net")["daily"]))
            for label, path in scenarios:
                stress_rows.append({"portfolio": portfolio, "scenario": label,
                                    "net_pnl_rub": float(path["r"].sum() * ST["capital_rub"]),
                                    **{key + "_rub": float(path[key].sum()) for key in
                                       ("price_pnl", "execution_pnl", "dividend_cash", "commission", "spread", "borrow")}})
            rows.extend({"сигнал": name, "cost_mode": mode, **v} for v in measured_windows(x, portfolio_ic, signal, fitness_cache))
    if not curves:
        return skipped("Нет исполненных сделок ни в одной стратегии")
    # Component replays run once at final publication, outside the periodic observer.
    if final_publication:
        component_rows = []
        mode = "net" if "net" in modes else modes[0]
        for fid in FIDS:
            if NF == 1:
                path = curves.get(f"{all_label} · {COST_LABELS[mode]}")
            else:
                individual = pd.DataFrame(score({refits[0]: [fid]}, None), index=dates, columns=secids)
                path = simulate_vwap(individual, panel, listed, ST, record=False, cost_mode=mode)["daily"]
            if path is not None:
                individual_ic = pd.Series(IC[:, FIX[fid]], index=dates)
                component_rows.extend({"id": fid, "cost_mode": mode, **v}
                                      for v in measured_windows(path, individual_ic))
        pd.DataFrame(component_rows).to_csv(out / "component_metrics.csv", index=False)

        def seed_signal(code):
            raw_seed = factor_wide(code, panel).reindex(index=dates, columns=secids).where(listed)
            ranked = centered_rank(raw_seed)
            sign = -1 if daily_ic(ranked)[train_rows].mean() < 0 else 1
            if BOOK["weighting"] == "linear_raw":
                from factor_portfolio.vwap_execution import signal_component
                ranked = signal_component(raw_seed)
            return sign * ranked.to_numpy(dtype=float)

        seed_ids, controls = evidence.seed_controls(exp_dir, listed, refits[0], seed_signal)
        if controls:
            reference = next(v for name, v in curves.items() if name.endswith(" · " + COST_LABELS[mode]))
            calendar = reference.index.normalize().unique()
            books = []
            for key, signal in controls.items():
                ledger = simulate_vwap(signal, panel, listed, ST, record=False, cost_mode=mode)["daily"]
                if not ledger.index.equals(reference.index):
                    raise ValueError("Comparison portfolio dates differ from the final book")
                records = list(measured_windows(ledger, daily_ic(signal), signal, {}))
                daily = ledger["r"].groupby(ledger.index.normalize()).sum() * ST["capital_rub"]
                books.append(dict(id=key, label={"initial_pool": "Исходный пул",
                                  "initial_pool_admitted": "Исходный пул после статотбора"}[key],
                                  members=seed_ids[key], pnl_rub=daily.to_list(),
                                  windows=json.loads(pd.DataFrame(records).to_json(orient="records", double_precision=15))))
            (out / "portfolio_comparisons.json").write_text(json.dumps(dict(
                cost_mode=mode, capital_rub=ST["capital_rub"], dates=calendar.strftime("%Y-%m-%d").tolist(),
                method="Stage 2 on the frozen seed family only; equal signal weights, IS signs",
                portfolios=books), ensure_ascii=False, allow_nan=False))
            evidence.plot_controls(out, books, calendar, reference["r"].groupby(reference.index.normalize()).sum()
                                   * ST["capital_rub"])

        if evaluator is not None:
            cards = {}
            for role, lo, hi in [("val", VAL_START, VAL_END), ("oos", TEST_START, TEST_END)]:
                if role == "oos" and not observed_oos:
                    continue
                prefix = panel.loc[panel.index.get_level_values("begin").normalize() <= hi]
                if prefix.empty or prefix.index.get_level_values("begin").max().normalize() < lo:
                    continue
                for fid in FIDS:
                    factor = factor_wide((exp_dir / "all_elites" / fid / "strategy.py").read_text(), prefix)
                    card = evaluator.validate(prefix, factor, readout_start=lo, strict=True)
                    cards.setdefault(fid, {})[role] = dict(start=str(lo.date()),
                        end=str(prefix.index.get_level_values("begin").max().date()), metrics=card)
            (out / "component_evaluator.json").write_text(json.dumps(
                dict(objective=evaluator.FITNESS_METRIC, fitness_book=evaluator.FITNESS_BOOK, components=cards),
                ensure_ascii=False, allow_nan=False))

    res = pd.DataFrame(rows)

    from foundation.curve_checks import check_curve
    diagnostics = {name: check_curve(x["r"], reinvest=False) for name, x in curves.items()}
    out.mkdir(parents=True, exist_ok=True)
    (out / "curve_checks.json").write_text(json.dumps(diagnostics, indent=2, ensure_ascii=False) + "\n")
    (out / "strategy.yaml").write_text(yaml.safe_dump(ST, allow_unicode=True, sort_keys=False))
    res.to_csv(out / "metrics.csv", index=False)
    if window_bars:
        pd.concat(window_bars.values()).to_csv(out / "window_bars.csv", index=False)
    pd.DataFrame(stress_rows).to_csv(out / "cost_attribution.csv", index=False)
    (out / "journals.json").write_text(json.dumps(journals, ensure_ascii=False, indent=2) + "\n")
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
    (out / "status.json").write_text(json.dumps({"status": "ok", "observed_oos": observed_oos, "weighting": BOOK["weighting"], "selection_mode": SEL["mode"], "report_costs": list(modes), "curves": list(curves)}, ensure_ascii=False, indent=2) + "\n")
    print(f"finale: {out}")
    return 0


def _plot(curves: dict, rate: pd.Series, res: pd.DataFrame, path: Path, exp: int, ST: dict, nf: int) -> None:
    """Капитал и просадка без реинвестирования, таблица метрик снизу (общая временная шкала)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from foundation.costs import report_costs

    fig = plt.figure(figsize=(14, 11.5))
    gs = fig.add_gridspec(3, 1, height_ratios=[2.6, 1.0, 1.5], hspace=0.28)
    a1, a2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    colors = ["#d35e3c", "#3a70b8"]
    portfolios = list(dict.fromkeys(name.rsplit(" · ", 1)[0] for name in curves))
    codes = {name: f"П{i + 1}" for i, name in enumerate(portfolios)}
    idx = None
    for i, (name, x) in enumerate(curves.items()):
        c = colors[(i // len(report_costs())) % len(colors)]
        style = "--" if name.endswith("без издержек") else "-"
        eq = 1 + x["r"].cumsum()
        idx = eq.index
        code = codes[name.rsplit(" · ", 1)[0]]
        a1.plot(eq.index, eq, color=c, ls=style, lw=1.4, label=f"{code}: {name}")
        a2.plot(eq.index, 100 * (eq - np.maximum(eq.cummax(), 1.0)), color=c, ls=style, lw=1.0)
    ru = 1 + rate.loc[idx].cumsum()
    a1.plot(ru.index, ru, color="black", ls="--", lw=1.4, label="RUONIA")
    for ax in (a1, a2):
        ax.grid(alpha=0.25)
        ax.axvline(VAL_START, color="0.55", lw=0.8, ls=":")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    a1.set_xticklabels([])
    a1.text(VAL_START + pd.Timedelta(days=19), 0.98, "VAL", color="0.4", transform=a1.get_xaxis_transform(), va="top")
    if "OOS" in res["окно"].values:
        for ax in (a1, a2):
            ax.axvline(TEST_START, color="0.55", lw=0.8, ls=":")
        a1.text(TEST_START, .96, "OOS", transform=a1.get_xaxis_transform(), va="top")
    cost = ST["costs"]
    sizing = ("линейные веса по сигналу" if ST["book"]["weighting"] == "linear_raw"
              else f"лонг/шорт по {ST['book']['k_per_side']} бумаг")
    a1.set_title(f"exp_{exp}: портфель на {nf} альфах стадии 2, {sizing}, "
                 f"{float(ST['capital_rub']) / 1e6:g} млн, {cost['fee'] * 1e4:g} б.п., сделка ≤ "
                 f"{cost['participation'] * 100:g} % оборота, без реинвестирования\n"
                 f"Net: спред {cost.get('spread_bps', 0):g} б.п./сторона, заём {100 * cost.get('borrow_rate_annual', 0):g}% годовых; gross: без торговых издержек; дивиденды учтены",
                 loc="left", fontsize=10.5)
    a1.set_ylabel("Капитал / начальный")
    a2.set_ylabel("Просадка, % начального капитала")
    a2.set_xlabel("Время бара (Europe/Moscow)")
    a1.legend(loc="upper left", frameon=False, fontsize=9)
    ta = fig.add_subplot(gs[2])
    ta.axis("off")
    cols = ["доход в год, %", "сверх RUONIA, п.п.", "Sharpe", "MDD, %", "Calmar", "оборот, раз в год"]
    show = res[res["окно"].isin([FIT_LABEL, VAL_LABEL, "OOS"])]
    cell = [[f"{codes[r['сигнал'].rsplit(' · ', 1)[0]]} · {r['cost_mode']}", r["окно"]]
            + [f"{r[c]:.2f}" for c in cols] for _, r in show.iterrows()]
    labels = ["портфель", "окно", "доход\n%/год", "сверх RUONIA\nп.п./год", "Sharpe", "MDD, %", "Calmar", "оборот\nраз/год"]
    tb = ta.table(cellText=cell, colLabels=labels, loc="center", cellLoc="center",
                  colWidths=[.13, .17] + [.7 / 6] * 6)
    tb.auto_set_font_size(False)
    tb.set_fontsize(8.5)
    tb.scale(1, 1.45)
    for (row, col), cell in tb.get_celld().items():
        if row == 0:
            cell.set_height(cell.get_height() * 1.5)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    sys.exit(main())
