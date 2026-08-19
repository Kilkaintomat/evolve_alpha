#!/usr/bin/env python
"""Честные издержки короткой ноги для гонки комбайнеров B2 k=3/n_drop=2.

Поверх базового net каждого комбайнера (комиссия 3 бп с оборота, счёт
scripts/combiners_b2_k3n2.py) вычитаются реальные издержки короткой ноги
(конвенция 2026-08-14, та же, что net_honest в scripts/backtest.py):

  * заём бумаг: спред ALPHA_BORROW_SPREAD (дефолт 2% годовых) на короткий
    гросс, ACT/365, каждый календарный день;
  * дивиденд шорта: панель списывает 0.87 дивиденда, кредитору причитается
    полный, доплата 0.13 x дивиденд/цена на короткий нотионал в экс-дату.

Упущенная ставка на выручку от короткой продажи НЕ вычитается
(rebate_proceeds=True): считается заработок самого сигнала.

Механика: композиты берутся из кэшей composite_<arm>.parquet каталога гонки,
книга пересимулируется той же b2-веткой (simulate_beta_neutral k=3/n=2, окно
режется по правому краю), базовый net обязан совпасть с daily_<arm>_<win>.csv
побитово (паритет печатается и проверяется), после чего считается оверлей
ls_frictions по исполненным весам.

Дополнительно пишется контур с перекладкой кэша: net_ruonia = net_honest +
RUONIA на свободные деньги (капитал минус длинная нога, ~50% при гроссе 1;
выручка шорта не зарабатывает, ребейта в РФ нет).

Выход в каталог гонки (b2_k3n2 или b2_k3n2_strong при --tag strong):
  daily_<arm>_<win>.csv         + колонки net_honest, equity_honest,
                                  net_ruonia, equity_ruonia
  <arm>__b2k3n2.json            + поля net_pnl_honest, sharpe_honest,
                                  max_drawdown_honest, short_carry_ann,
                                  short_div_ann в каждом окне
  summary_net_honest.md         таблица арм x окно по честным метрикам
  figs/fig_net_honest_<win>.pdf|png   кривые честного капитала + бенчмарки

Запуск (только tmux, ~10 минут на набор):
    PYTHONPATH=src .venv/bin/python scripts/combiners_b2_k3n2_honest.py
    PYTHONPATH=src .venv/bin/python scripts/combiners_b2_k3n2_honest.py --tag strong
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PANEL_DIR = ROOT / "data" / "panel_holdout_202603_202607"
COMB_ROOT = ROOT / "experiments" / "holdout26_combiners"
ARMS = ["equal_rank_fit", "ic_blend", "ridge", "elasticnet",
        "lightgbm", "lightgbm_wf", "xgboost", "logreg", "lambdarank", "alstm"]
WINDOW_DEFS: dict[str, tuple[str, str | None]] = {
    "fit": ("2014-01-01", "2022-12-31"),
    "val": ("2023-01-01", "2024-12-31"),
    "w202501": ("2025-01-01", None),
    "w202601": ("2026-01-01", None),
    "w202603": ("2026-03-01", None),
}


def _bootstrap_env(exp: int) -> None:
    meta = json.loads(
        (ROOT / "experiments" / f"exp_{exp}" / "run_meta.json").read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ[key] = str(val)
    if meta.get("fitness_book"):
        os.environ["ALPHA_FITNESS_BOOK"] = str(meta["fitness_book"])
    os.environ["ALPHA_PANEL_DIR"] = str(PANEL_DIR)
    os.environ["ALPHA_PARTITION"] = "test"


def main() -> None:
    ap = argparse.ArgumentParser(
        description="честные издержки короткой ноги для гонки комбайнеров B2")
    ap.add_argument("--exp", type=int, default=22)
    ap.add_argument("--tag", default="",
                    help="суффикс каталога гонки, например strong")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--n-drop", type=int, default=2)
    ap.add_argument("--windows", default=",".join(WINDOW_DEFS))
    args = ap.parse_args()
    win_names = [w.strip() for w in args.windows.split(",") if w.strip()]

    _bootstrap_env(args.exp)
    sys.path.insert(0, str(ROOT / "src"))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
    from foundation.panel_loader import load_panel, load_benchmark
    from foundation.market_series import ruonia_daily_rate
    from foundation.annualization import ANNUAL_BARS
    from foundation.holdout_lock import require_unlocked
    from factor_portfolio.beta_neutral import simulate_beta_neutral
    from factor_portfolio.ls_frictions import (BORROW_SPREAD, ruonia_daily,
                                               short_carry_cost,
                                               short_div_penalty)

    require_unlocked(args.exp)
    suffix = f"_{args.tag}" if args.tag else ""
    out_dir = COMB_ROOT / f"b2_k{args.k}n{args.n_drop}{suffix}"
    figs = out_dir / "figs"
    figs.mkdir(parents=True, exist_ok=True)
    label = f"exp_{args.exp}" + (f" {args.tag}" if args.tag else "")
    print(f"каталог гонки: {out_dir}, спред заёма {BORROW_SPREAD:.2%} годовых",
          flush=True)

    panel = load_panel("train_val_test")
    begin_lv = panel.index.get_level_values("begin")
    bars = begin_lv.unique().sort_values()
    sim_stop = bars[-1]
    ruo_full = ruonia_daily_rate(panel)
    mcftrr_full = load_benchmark("train_val_test")
    imoex_full = panel["imoex"].groupby(level="begin").first()
    windows = {}
    for w in win_names:
        start, stop = WINDOW_DEFS[w]
        windows[w] = (pd.Timestamp(start),
                      sim_stop if stop is None else
                      min(pd.Timestamp(stop), sim_stop))

    plt.rcParams.update({
        "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
        "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
        "axes.edgecolor": "#6A7280", "axes.linewidth": 0.7,
        "axes.spines.top": False, "axes.spines.right": False,
        "xtick.color": "#6A7280", "ytick.color": "#6A7280",
        "text.color": "#20242B", "axes.labelcolor": "#20242B",
        "grid.color": "#E3E6EA", "grid.linewidth": 0.6,
    })
    # контрастная палитра tab10: соседние линии различимы, порядок = порядок
    # легенды (лучший сверху); итог окна выносится в подпись легенды
    palette = ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728", "#9467BD",
               "#8C564B", "#E377C2", "#7F7F7F", "#BCBD22", "#17BECF"]

    honest_paths: dict[str, dict[str, pd.Series]] = {w: {} for w in win_names}
    cards: dict[str, dict[str, dict]] = {}
    for arm in ARMS:
        comp_p = out_dir / f"composite_{arm}.parquet"
        res_p = out_dir / f"{arm}__b2k3n2.json"
        if not comp_p.is_file() or not res_p.is_file():
            print(f"{arm}: нет composite/json, пропуск", flush=True)
            continue
        t0 = time.time()
        rec = json.loads(res_p.read_text())
        cards[arm] = rec.setdefault("windows", {})
        # быстрый перезапуск: если оверлей уже посчитан (json + колонка в daily),
        # симуляция не нужна, ряды берутся из кэша
        cached = all("net_pnl_ruonia" in cards[arm].get(w, {}) for w in win_names)
        if cached:
            for win in win_names:
                daily = pd.read_csv(out_dir / f"daily_{arm}_{win}.csv",
                                    index_col=0, parse_dates=True)
                if ("equity_honest" not in daily.columns
                        or "equity_ruonia" not in daily.columns):
                    cached = False
                    break
                hp = daily["equity_honest"]
                honest_paths[win][arm] = hp / hp.iloc[0]
        if cached:
            print(f"{arm}: оверлей из кэша", flush=True)
            continue
        comp = pd.read_parquet(comp_p)
        comp.index = pd.DatetimeIndex(comp.index)
        for win, (start, stop) in windows.items():
            panel_win = panel if stop >= sim_stop else panel[begin_lv <= stop]
            res = simulate_beta_neutral(comp, panel_win, sim_start=start,
                                        sim_stop=stop, top_k=args.k,
                                        n_drop=args.n_drop)
            daily_p = out_dir / f"daily_{arm}_{win}.csv"
            daily = pd.read_csv(daily_p, index_col=0, parse_dates=True)
            # база честного ряда = кэшированный net гонки (авторитет);
            # пересимуляция нужна только ради весов для оверлея издержек.
            # Дрейф пересчёта на уровне 1e-16 (шум порядка операций) допустим:
            # на carry/divpen масштаба 1e-4 он не влияет.
            net = daily["net"]
            drift = float((res.net.reindex(daily.index) - net).abs().max())
            if not (drift < 1e-9):
                raise SystemExit(
                    f"{arm}/{win}: базовый net разошёлся с daily-кэшем "
                    f"(max |diff|={drift:.3e}); симуляция не воспроизвелась")
            if drift > 0.0:
                print(f"  {arm}/{win}: дрейф пересчёта {drift:.1e}", flush=True)
            # веса книги: строка t = позиция после сделки бара t, доходность и
            # заём она несёт на баре t+1 -> shift(1) под контракт ls_frictions
            w_exec = res.weights.shift(1).reindex(net.index)
            carry = short_carry_cost(w_exec, panel_win,
                                     rebate_proceeds=True).fillna(0.0)
            divpen = short_div_penalty(w_exec, panel_win).fillna(0.0)
            net_honest = net - carry - divpen
            hp = (1.0 + net_honest).cumprod()
            # контур с перекладкой: свободные деньги (1 - длинный гросс) в RUONIA
            gl = w_exec.clip(lower=0.0).sum(axis=1)
            cash_frac = (1.0 - gl).clip(lower=0.0)
            ruo_gain = (ruonia_daily(panel_win, net.index)
                        * cash_frac).fillna(0.0)
            net_ruo = net_honest + ruo_gain
            rp = (1.0 + net_ruo).cumprod()
            daily["net_honest"] = net_honest
            daily["equity_honest"] = hp
            daily["net_ruonia"] = net_ruo
            daily["equity_ruonia"] = rp
            daily.to_csv(daily_p)
            hraw = net_honest.to_numpy()
            peak = hp.cummax()
            cards[arm].setdefault(win, {}).update({
                "net_pnl_honest": float(hp.iloc[-1] - 1.0) if len(hp) else 0.0,
                "sharpe_honest": float(hraw.mean() / hraw.std(ddof=1)
                                       * np.sqrt(ANNUAL_BARS))
                if len(hraw) > 2 and float(hraw.std(ddof=1)) > 1e-12
                else float("nan"),
                "max_drawdown_honest": float((1.0 - hp / peak).max())
                if len(hp) else 0.0,
                "short_carry_ann": float(carry.mean() * ANNUAL_BARS)
                if len(carry) else 0.0,
                "short_div_ann": float(divpen.mean() * ANNUAL_BARS)
                if len(divpen) else 0.0,
                "net_pnl_ruonia": float(rp.iloc[-1] - 1.0) if len(rp) else 0.0,
                "sharpe_ruonia": float(net_ruo.mean() / net_ruo.std(ddof=1)
                                       * np.sqrt(ANNUAL_BARS))
                if len(net_ruo) > 2 and float(net_ruo.std(ddof=1)) > 1e-12
                else float("nan"),
                "max_drawdown_ruonia": float((1.0 - rp / rp.cummax()).max())
                if len(rp) else 0.0,
                "cash_frac_mean": float(cash_frac.mean())
                if len(cash_frac) else 0.0,
                "ruonia_gain_ann": float(ruo_gain.mean() * ANNUAL_BARS)
                if len(ruo_gain) else 0.0,
            })
            honest_paths[win][arm] = hp / hp.iloc[0]
        res_p.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
        print(f"{arm}: {len(windows)} окон за {time.time() - t0:.0f}с", flush=True)

    # --- сводка ---------------------------------------------------------------
    lines = [f"# Честный бэктест комбайнеров B2 k={args.k}/n_drop={args.n_drop} "
             f"({label})", "",
             "net_honest = net (комиссия 3 бп) минус заём бумаг "
             f"{BORROW_SPREAD:.0%} годовых на короткий гросс (ACT/365) минус "
             "доплата 0.13 дивиденда по короткой ноге в экс-дату. Упущенная "
             "ставка на выручку не вычитается: это заработок самого сигнала. "
             "Sharpe сырой, без вычета RUONIA (правило 2026-07-30).", ""]
    for win in win_names:
        rows = []
        for arm, wins in cards.items():
            c = wins.get(win)
            if c and "net_pnl_honest" in c:
                rows.append((arm, c))
        if not rows:
            continue
        rows.sort(key=lambda t: -t[1]["net_pnl_honest"])
        c0 = rows[0][1]
        lines += [f"## Окно {win} ({c0['start']}..{c0['stop']}), "
                  "бэктест B2 бета-нейтральные хвосты, исполнение close t+1", "",
                  "| комбайнер | net_pnl | net_pnl_honest | sharpe_honest | "
                  "mdd_honest | заём, %год | дивиденд, %год |",
                  "|---|---|---|---|---|---|---|"]
        for arm, c in rows:
            lines.append(
                f"| {arm} | {c['net_pnl']:+.1%} | {c['net_pnl_honest']:+.1%} | "
                f"{c['sharpe_honest']:+.2f} | {c['max_drawdown_honest']:.1%} | "
                f"{c['short_carry_ann']:.2%} | {c['short_div_ann']:.2%} |")
        # бенчмарки строками (правило 2026-07-30: RUONIA и IMOEX в каждой
        # таблице); у бенчмарков издержек нет, обе колонки pnl равны
        bmk = pd.read_csv(out_dir / f"benchmarks_{win}.csv",
                          index_col=0, parse_dates=True)
        for col, name in (("mcftrr_ret", "MCFTRR (IMOEX полной доходности)"),
                          ("imoex_ret", "IMOEX (ценовой)"),
                          ("ruonia_ret", "RUONIA")):
            r = bmk[col]
            eq = (1.0 + r).cumprod()
            pnl = float(eq.iloc[-1] - 1.0)
            sh = (float(r.mean() / r.std(ddof=1) * np.sqrt(ANNUAL_BARS))
                  if len(r) > 2 and float(r.std(ddof=1)) > 1e-12
                  else float("nan"))
            mdd = float((1.0 - eq / eq.cummax()).max())
            lines.append(f"| {name} | {pnl:+.1%} | {pnl:+.1%} | {sh:+.2f} | "
                         f"{mdd:.1%} | 0.00% | 0.00% |")
        lines.append("")
    (out_dir / "summary_net_honest.md").write_text("\n".join(lines))

    # --- фигуры ---------------------------------------------------------------
    for win, series in honest_paths.items():
        if not series:
            continue
        idx = next(iter(series.values())).index
        mcftrr = mcftrr_full.reindex(idx).ffill()
        imoex = imoex_full.reindex(idx).ffill()
        ruo = ruo_full.reindex(idx).fillna(0.0).copy()
        if len(ruo):
            ruo.iloc[0] = 0.0
        fig, ax = plt.subplots(figsize=(7.6, 3.8))
        # цифра легенды = net_pnl_honest таблицы (включая первый бар окна), а
        # не итог нормированной кривой: расходятся на доходность первого бара
        order = sorted(series,
                       key=lambda a: -cards[a][win]["net_pnl_honest"])
        for i, arm in enumerate(order):
            pnl = cards[arm][win]["net_pnl_honest"]
            ax.plot(series[arm].index, series[arm],
                    color=palette[i % len(palette)], lw=1.1,
                    label=f"{arm} {pnl:+.1%}")
        b_mc = mcftrr / mcftrr.iloc[0]
        b_im = imoex / imoex.iloc[0]
        b_ru = (1.0 + ruo).cumprod()
        ax.plot(idx, b_mc, color="#20242B", lw=1.3, ls="--",
                label=f"MCFTRR {float(b_mc.iloc[-1]) - 1.0:+.1%}")
        ax.plot(idx, b_im, color="#6A7280", lw=1.0, ls="-.",
                label=f"IMOEX {float(b_im.iloc[-1]) - 1.0:+.1%}")
        ax.plot(idx, b_ru, color="#8A8983", lw=1.3, ls=":",
                label=f"RUONIA {float(b_ru.iloc[-1]) - 1.0:+.1%}")
        start, stop = windows[win]
        ax.set_title(f"Честный бэктест комбайнеров, B2 k={args.k}/n={args.n_drop}, "
                     f"{label}, окно {win} {start.date()}..{stop.date()}")
        ax.set_ylabel("капитал, х от старта окна")
        ax.grid(True, axis="y")
        ax.legend(frameon=False, fontsize=7, ncol=2)
        for ext in ("pdf", "png"):
            fig.savefig(figs / f"fig_net_honest_{win}.{ext}")
        plt.close(fig)
    print(f"выход: {out_dir} (summary_net_honest.md, daily_* с net_honest, "
          f"figs/fig_net_honest_*.pdf|png)", flush=True)


if __name__ == "__main__":
    main()
