#!/usr/bin/env python
"""Бэктест композита эксперимента на произвольной панели: путь к данным на входе.

Сигнал: композит стадии 3 (П-21) по факторам experiments/exp_<N>/selected/, то есть
центрированный pct-ранг каждого фактора со знаком, делённый на число факторов. Знаки
по умолчанию каузальные (--signs fit): sign(rank_icir) на окне SIM_START..TRAIN_END
(2014-2022), look-ahead нет. Режим --signs val берёт знаки паспорта П-21
(rank_icir_val), он оставлен для сверки со старыми отчётами.

Книга: --book b2 (бета-нейтральные хвосты, simulate_beta_neutral, по умолчанию) или
b1 (long-only top-k/drop-n, simulate_topk_dropout). Портфель по умолчанию k=3,
n_drop=2, комиссия 3 бп, исполнение close t+1. Факторы по умолчанию
experiments/exp_22/selected (--factors переопределяет каталог), панель по умолчанию
data/panel_holdout_202603_202607 (--panel переопределяет).

Окна (по умолчанию все пять): full 2014..конец панели, val 2023-2024,
w202501 / w202601 / w202603 от своей даты до конца панели. Правый край окна режется по
индексу, левый край панели НЕ трогается: гейт вселенной MIN_HISTORY_BARS=250 считает
историю имени внутри переданной панели, и срез слева обнуляет её (дефект 2026-08-04).
Конец симуляции = последний бар поданной панели, а не константа. Окна за пределами
VAL требуют партиции test и вскрытого холдаута (foundation.holdout_lock).

Окружение прогона восстанавливается из experiments/exp_<N>/run_meta.json (константы
ALPHA_*, книга фитнеса, контракт), панель берётся из --panel.

Выход (--out, по умолчанию experiments/exp_<N>/backtest). Кэш сигнала общий для
обеих книг и лежит в корне --out, результаты книги в подкаталоге b1/ или b2/:
  composite_<signs>.parquet, signs_fit.json   кэш комбинации и знаков (корень --out)
  <book>/equity_<win>.csv       net и пути стратегии + MCFTRR + IMOEX + RUONIA
  <book>/metrics.json|csv       строка = окно, плюс бенчмарки
  <book>/fig_equity_<win>.pdf|png             пути к 1 на старте окна

Примеры:
    PYTHONPATH=src .venv/bin/python scripts/backtest.py         # B2 k=3/n=2, exp_22
    PYTHONPATH=src .venv/bin/python scripts/backtest.py --book b1
    PYTHONPATH=src .venv/bin/python scripts/backtest.py --windows val --panel data/panel
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FEE_BPS = 3.0
DEF_EXP = 22
DEF_PANEL = "data/panel_holdout_202603_202607"
DEF_WINDOWS = "full,val,w202501,w202601,w202603"


def _bootstrap_env(exp: int | None, panel_dir: str) -> dict:
    """ALPHA_* прогона до импорта foundation; панель из аргумента --panel."""
    meta = {}
    if exp is not None:
        mp = ROOT / "experiments" / f"exp_{exp}" / "run_meta.json"
        if mp.exists():
            meta = json.loads(mp.read_text())
            for key, val in (meta.get("constants") or {}).items():
                if key.startswith("ALPHA_"):
                    os.environ[key] = str(val)
            if meta.get("fitness_book"):
                os.environ["ALPHA_FITNESS_BOOK"] = str(meta["fitness_book"])
            contract = meta.get("contract_dir")
            if contract and not Path(contract).is_dir():
                # в паспорте абсолютный путь машины прогона; на другом сервере
                # контракт лежит в клоне под src/alpha_factors_run/exp<N>
                fallback = ROOT / "src" / "alpha_factors_run" / f"exp{exp}"
                contract = str(fallback) if fallback.is_dir() else None
            if contract:
                os.environ["ALPHA_HELPER_DIR"] = contract
    os.environ["ALPHA_PANEL_DIR"] = str(panel_dir)
    return meta


def _sign_passport(rec: dict) -> float:
    for key in ("rank_icir_val", "rank_ic"):
        v = rec.get(key)
        if v is not None and v == v:
            return 1.0 if float(v) >= 0 else -1.0
    return 1.0


def main() -> None:
    ap = argparse.ArgumentParser(
        description="бэктест композита selected-факторов эксперимента")
    ap.add_argument("--exp", type=int, default=DEF_EXP,
                    help="эксперимент: паспорт run_meta.json, замок отложенной "
                         "выборки и дефолтный каталог факторов (дефолт 22)")
    ap.add_argument("--factors", default=None,
                    help="каталог отобранных факторов (подкаталоги с factor.py); "
                         "дефолт experiments/exp_<N>/selected")
    ap.add_argument("--composite", default=None,
                    help="готовая комбинация parquet вместо пересчёта по факторам")
    ap.add_argument("--panel", default=DEF_PANEL,
                    help=f"каталог панели train/val/test.parquet (дефолт {DEF_PANEL})")
    ap.add_argument("--book", choices=("b1", "b2"), default="b2",
                    help="b2 бета-нейтральные хвосты (дефолт), b1 long-only top-k/drop-n")
    ap.add_argument("--k", type=int, default=3, help="размер книги top-k")
    ap.add_argument("--n-drop", type=int, default=2, help="замен за бар")
    ap.add_argument("--fee-bps", type=float, default=FEE_BPS,
                    help="комиссия, базисные пункты за сторону")
    # Устойчивость к издержкам (2026-09-03). Комиссия 3 б.п. это ДОПУЩЕНИЕ, а не
    # измеренная величина: реальный сбор зависит от тарифа, проскальзывания и глубины
    # стакана, а на часовом контуре книга торгует в десять раз чаще, поэтому чувствитель-
    # ность к этому числу там качественно выше. Прогон exp_30 разбился ровно об издержки:
    # медианный годовой оборот B2 1240 при 3 б.п. с каждой стороны съедал около 37%
    # капитала в год. Свип пересчитывает ТУ ЖЕ книгу на нескольких уровнях комиссии и
    # пишет отдельную таблицу; основной результат считается на --fee-bps, как и раньше.
    ap.add_argument("--fee-sweep", default="",
                    help="уровни комиссии в б.п. через запятую (например 3,5,10): книга "
                         "пересчитывается на каждом, результат в fee_sweep.{json,csv}")
    ap.add_argument("--windows", default=DEF_WINDOWS,
                    help="окна через запятую; только val не требует холдаута")
    ap.add_argument("--signs", choices=("fit", "val"), default="fit",
                    help="fit: sign(rank_icir) на 2014-2022 без look-ahead (дефолт); "
                         "val: знаки паспорта П-21")
    ap.add_argument("--out", default=None,
                    help="куда писать (дефолт experiments/exp_<N>/backtest)")
    ap.add_argument("--with-ruonia", action="store_true",
                    help="только b2: третий ряд net_ruonia = честный бэктест + "
                         "перекладка свободных денег (капитал минус длинная "
                         "нога) в RUONIA; выручка шорта не зарабатывает")
    args = ap.parse_args()
    if args.with_ruonia and args.book != "b2":
        raise SystemExit("--with-ruonia реализован только для книги b2")

    win_names = [w.strip() for w in args.windows.split(",") if w.strip()]
    need_test = any(w != "val" for w in win_names)
    out_root = Path(args.out) if args.out else \
        ROOT / "experiments" / f"exp_{args.exp}" / "backtest"
    out_dir = out_root / args.book
    out_dir.mkdir(parents=True, exist_ok=True)
    factors_dir = Path(args.factors) if args.factors else \
        ROOT / "experiments" / f"exp_{args.exp}" / "selected"

    meta = _bootstrap_env(args.exp, args.panel)
    if need_test:
        os.environ["ALPHA_PARTITION"] = "test"
    sys.path.insert(0, str(ROOT / "src"))
    helper_dir = os.environ.get("ALPHA_HELPER_DIR")
    if helper_dir:
        sys.path.insert(0, helper_dir)

    import numpy as np
    import pandas as pd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from foundation.panel_loader import load_panel, load_benchmark
    from foundation.market_series import ruonia_daily_rate, ic_target
    from foundation.splits import SIM_START, TRAIN_END
    from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
    from foundation.annualization import ANNUAL_BARS
    from foundation.scoring import calmar_from_path
    from factor_research.ic_metrics import icir, ic_series
    from factor_portfolio.topk_sim import simulate_topk_dropout, _ulcer_index

    if need_test:
        from foundation.holdout_lock import require_unlocked
        require_unlocked(args.exp)

    partition = "train_val_test" if need_test else "train_val"
    panel = load_panel(partition)
    begin_lv = panel.index.get_level_values("begin")
    bars = begin_lv.unique().sort_values()
    sim_stop = bars[-1]
    print(f"панель {args.panel} ({partition}): {bars[0].date()}..{sim_stop.date()}, "
          f"{len(bars)} баров", flush=True)

    # Предикат need_test выше имённый (любое окно кроме val требует партицию test),
    # поэтому даже окна fit / y2024, целиком лежащие до конца VAL, требуют вскрытый
    # холдаут. Осознанно не трогаем: календарные окна добавлены для сравнения библиотек
    # на экспериментах, где холдаут уже вскрыт (exp_22).
    all_windows = {"full": ("2014-01-01", sim_stop),
                   "fit": ("2014-01-01", pd.Timestamp("2022-12-31")),
                   "val": ("2023-01-01", pd.Timestamp("2024-12-31")),
                   "y2024": ("2024-01-01", pd.Timestamp("2024-12-31")),
                   "y2025": ("2025-01-01", pd.Timestamp("2025-12-31")),
                   "y2026": ("2026-01-01", sim_stop),
                   "w202501": ("2025-01-01", sim_stop),
                   "w202601": ("2026-01-01", sim_stop),
                   "w202603": ("2026-03-01", sim_stop)}
    windows = {}
    for w in win_names:
        if w not in all_windows:
            raise SystemExit(f"неизвестное окно '{w}' (есть: {','.join(all_windows)})")
        start, stop = all_windows[w]
        if pd.Timestamp(start) > sim_stop:
            print(f"окно {w}: начало {start} позже конца панели, пропускаю", flush=True)
            continue
        windows[w] = (pd.Timestamp(start), min(pd.Timestamp(stop), sim_stop))

    # --- композит -----------------------------------------------------------------
    tag = "fit" if args.signs == "fit" else "val"
    cache = Path(args.composite) if args.composite else \
        out_root / f"composite_{tag}.parquet"
    if cache.exists():
        comp = pd.read_parquet(cache)
        comp.index = pd.DatetimeIndex(comp.index)
        print(f"композит из кэша: {cache} {comp.shape}", flush=True)
    else:
        base = factors_dir
        recs = {d.name: d for d in sorted(base.iterdir())
                if d.is_dir() and (d / "factor.py").exists()}
        if not recs:
            raise SystemExit(f"нет факторов в {base}")
        print(f"selected-факторов: {len(recs)}, считаю вайды", flush=True)
        wides: dict[str, pd.DataFrame] = {}
        for i, (fid, d) in enumerate(recs.items(), 1):
            ns: dict = {}
            exec(compile((d / "factor.py").read_text(), f"<{fid}>", "exec"), ns)
            F = ns["entrypoint"](panel)
            F = F.unstack("secid") if isinstance(F, pd.Series) else F
            F.index.name, F.columns.name = "begin", "secid"
            wides[fid] = F.astype(float)
            if i % 10 == 0 or i == len(recs):
                print(f"  вайды: {i}/{len(recs)}", flush=True)

        if args.signs == "val":
            signs = {fid: _sign_passport(
                json.loads((d / "metrics.json").read_text()))
                for fid, d in recs.items()}
        else:
            # sign(rank_icir) на FIT-окне SIM_START..TRAIN_END, код stage2: каузально,
            # знак не подглядывает ни в VAL, ни в холдаут.
            sp = out_root / "signs_fit.json"
            if sp.is_file():
                signs = {k: float(v) for k, v in json.loads(sp.read_text()).items()}
            else:
                ret = panel["ret"].unstack("secid")
                target = ic_target(ret, panel,
                                   beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
                skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
                fit_dates = trim_window_tail(
                    target.index[(target.index >= SIM_START)
                                 & (target.index <= TRAIN_END)])
                fwd_fit = target.loc[fit_dates].shift(-skip)
                signs = {}
                for fid, w in wides.items():
                    F_fit = w.reindex(index=fit_dates, columns=fwd_fit.columns)
                    v = float(icir(F_fit, fwd_fit, method="spearman"))
                    if v != v:
                        v = float(ic_series(F_fit, fwd_fit, method="spearman").mean())
                    signs[fid] = 1.0 if (v != v or v >= 0) else -1.0
                sp.write_text(json.dumps(signs, ensure_ascii=False, indent=0))
                print(f"знаки fit записаны: {sp}", flush=True)

        n = len(wides)
        comp = None
        for fid, w in wides.items():
            r = w.rank(axis=1, pct=True)
            term = (r.sub(r.mean(axis=1), axis=0)) * (signs[fid] / n)
            comp = term if comp is None else comp.add(term, fill_value=0.0)
        comp.to_parquet(cache)
        print(f"кэш композита записан: {cache}", flush=True)

    # --- бенчмарки ------------------------------------------------------------------
    ruo_full = ruonia_daily_rate(panel)
    mcftrr_full = load_benchmark(partition)
    imoex_full = panel["imoex"].groupby(level="begin").first()

    # --- симуляция по окнам -----------------------------------------------------------
    # fee_bps*1e-4 и fee_bps/1e4 различаются последним битом float; b1 всегда считался
    # с первым вариантом, b2 со вторым (env-дефолт ALPHA_TK_FEE_BPS в beta_neutral.py).
    # Оба сохранены ради побитовой воспроизводимости прошлых прогонов.
    fee = args.fee_bps * 1e-4
    fee_b2 = args.fee_bps / 1e4
    combo = f"{args.book} k={args.k} n_drop={args.n_drop} fee={args.fee_bps:g}бп"
    plt.rcParams.update({
        "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
        "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
        "axes.edgecolor": "#6A7280", "axes.linewidth": 0.7,
        "axes.spines.top": False, "axes.spines.right": False,
        "xtick.color": "#6A7280", "ytick.color": "#6A7280",
        "text.color": "#20242B", "axes.labelcolor": "#20242B",
        "grid.color": "#E3E6EA", "grid.linewidth": 0.6,
    })

    win_metrics: dict[str, dict] = {}
    for win, (start, stop) in windows.items():
        # правый край окна режется по индексу; левый край панели НЕ трогать
        panel_win = panel if stop >= sim_stop else \
            panel[begin_lv <= stop]
        if args.book == "b1":
            sim = simulate_topk_dropout(comp, panel_win, sim_start=start,
                                        k=args.k, n_drop=args.n_drop, fee=fee)
            net, equity = sim["net"], sim["equity"]
            m = {kk: float(v) for kk, v in sim.items()
                 if isinstance(v, (int, float, np.floating))}
        else:
            from factor_portfolio.beta_neutral import simulate_beta_neutral
            res = simulate_beta_neutral(comp, panel_win, sim_start=start,
                                        sim_stop=stop, top_k=args.k,
                                        n_drop=args.n_drop, fee=fee_b2)
            net = res.net
            equity = (1.0 + net).cumprod()
            path = equity.to_numpy()
            ruo_win = ruo_full.reindex(net.index).fillna(0.0).copy()
            if len(ruo_win):
                ruo_win.iloc[0] = 0.0
            n_days = max(len(path), 1)
            cagr = float(path[-1] ** (ANNUAL_BARS / n_days) - 1.0) if len(path) else 0.0
            ruo_cagr = float(np.prod(1.0 + ruo_win.to_numpy())
                             ** (ANNUAL_BARS / n_days) - 1.0)
            ulcer = float(_ulcer_index(path))
            raw = net.to_numpy()
            downside = raw[raw < 0]
            sortino = (float(raw.mean() / downside.std(ddof=1) * np.sqrt(ANNUAL_BARS))
                       if downside.size > 2
                       and float(downside.std(ddof=1)) > 1e-12 else float("nan"))
            m = {kk: float(v) for kk, v in res.metrics.items()
                 if isinstance(v, (int, float, np.floating))}
            m.update({"cagr": cagr, "ruonia_cagr": ruo_cagr, "ulcer": ulcer,
                      "martin": float((cagr - ruo_cagr) / max(ulcer, 1e-3)),
                      "sortino": sortino,
                      "calmar": float(calmar_from_path(path))})
            # Честный ряд net_honest поверх net (конвенция 2026-08-14): реальные издержки
            # короткой ноги — заём бумаг по спреду ALPHA_BORROW_SPREAD (2% годовых) на
            # короткий гросс, ACT/365, плюс полный дивиденд с шорта (панель списывает
            # только 0.87, доплата 0.13). Упущенная ставка на выручку НЕ вычитается
            # (rebate_proceeds=True). Базовый net и его метрики не меняются.
            # weights книги: строка t = позиция ПОСЛЕ сделки бара t, доходность и заём
            # она несёт на баре t+1, поэтому shift(1) под контракт ls_frictions
            # (строка весов t умножается на строку доходности t).
            from factor_portfolio.ls_frictions import (short_carry_cost,
                                                       short_div_penalty)
            w_exec = res.weights.shift(1).reindex(net.index)
            carry = short_carry_cost(w_exec, panel_win,
                                     rebate_proceeds=True).fillna(0.0)
            divpen = short_div_penalty(w_exec, panel_win).fillna(0.0)
            net_honest = net - carry - divpen
            hp = (1.0 + net_honest).cumprod()
            hraw = net_honest.to_numpy()
            hpath = hp.to_numpy()
            hpeak = hp.cummax()
            hdown = hraw[hraw < 0]
            hcagr = (float(hpath[-1] ** (ANNUAL_BARS / n_days) - 1.0)
                     if len(hpath) else 0.0)
            hulcer = float(_ulcer_index(hpath))
            m.update({
                "net_pnl_honest": float(hp.iloc[-1] - 1.0) if len(hp) else 0.0,
                "cagr_honest": hcagr,
                "sharpe_honest": float(hraw.mean() / hraw.std(ddof=1)
                                       * np.sqrt(ANNUAL_BARS))
                if len(hraw) > 2 and float(hraw.std(ddof=1)) > 1e-12 else float("nan"),
                "sortino_honest": float(hraw.mean() / hdown.std(ddof=1)
                                        * np.sqrt(ANNUAL_BARS))
                if hdown.size > 2 and float(hdown.std(ddof=1)) > 1e-12
                else float("nan"),
                "max_drawdown_honest": float((1.0 - hp / hpeak).max())
                if len(hp) else 0.0,
                "ulcer_honest": hulcer,
                "martin_honest": float((hcagr - ruo_cagr) / max(hulcer, 1e-3)),
                "calmar_honest": float(calmar_from_path(hpath)),
                "short_carry_ann": float(carry.mean() * ANNUAL_BARS) if len(carry) else 0.0,
                "short_div_ann": float(divpen.mean() * ANNUAL_BARS) if len(divpen) else 0.0,
            })
            if args.with_ruonia:
                # Перекладка свободных денег в RUONIA поверх честного ряда:
                # зарабатывает капитал минус длинная нога (1 - long_gross ~ 0.5
                # при гроссе 1). Выручка от короткой продажи НЕ зарабатывает:
                # она лежит обеспечением у брокера, ребейта в РФ нет (ресёрч
                # 2026-08-14). Начисление то же, что у займа: ставка x
                # календарный зазор / 365 (ls_frictions.ruonia_daily).
                from factor_portfolio.ls_frictions import ruonia_daily
                gl = w_exec.clip(lower=0.0).sum(axis=1)
                cash_frac = (1.0 - gl).clip(lower=0.0)
                ruo_gain = (ruonia_daily(panel_win, net.index) * cash_frac).fillna(0.0)
                net_ruo = net_honest + ruo_gain
                rp = (1.0 + net_ruo).cumprod()
                rraw = net_ruo.to_numpy()
                rpath = rp.to_numpy()
                rpeak = rp.cummax()
                rdown = rraw[rraw < 0]
                rcagr = (float(rpath[-1] ** (ANNUAL_BARS / n_days) - 1.0)
                         if len(rpath) else 0.0)
                rulcer = float(_ulcer_index(rpath))
                m.update({
                    "net_pnl_ruonia": float(rp.iloc[-1] - 1.0) if len(rp) else 0.0,
                    "cagr_ruonia": rcagr,
                    "sharpe_ruonia": float(rraw.mean() / rraw.std(ddof=1)
                                           * np.sqrt(ANNUAL_BARS))
                    if len(rraw) > 2 and float(rraw.std(ddof=1)) > 1e-12
                    else float("nan"),
                    "sortino_ruonia": float(rraw.mean() / rdown.std(ddof=1)
                                            * np.sqrt(ANNUAL_BARS))
                    if rdown.size > 2 and float(rdown.std(ddof=1)) > 1e-12
                    else float("nan"),
                    "max_drawdown_ruonia": float((1.0 - rp / rpeak).max())
                    if len(rp) else 0.0,
                    "ulcer_ruonia": rulcer,
                    "martin_ruonia": float((rcagr - ruo_cagr) / max(rulcer, 1e-3)),
                    "calmar_ruonia": float(calmar_from_path(rpath)),
                    "cash_frac_mean": float(cash_frac.mean()) if len(cash_frac) else 0.0,
                    "ruonia_gain_ann": float(ruo_gain.mean() * ANNUAL_BARS)
                    if len(ruo_gain) else 0.0,
                })

        strat = equity / equity.iloc[0]
        idx = net.index
        mcftrr = mcftrr_full.reindex(idx).ffill()
        imoex = imoex_full.reindex(idx).ffill()
        ruo = ruo_full.reindex(idx).fillna(0.0).copy()
        if len(ruo):
            ruo.iloc[0] = 0.0
        paths = pd.DataFrame({
            "net": net, "strategy": strat,
            "mcftrr": mcftrr / mcftrr.iloc[0],
            "imoex": imoex / imoex.iloc[0],
            "ruonia": (1.0 + ruo).cumprod(),
        })
        if args.book == "b2":
            paths.insert(2, "net_honest", net_honest)
            paths.insert(3, "strategy_honest", hp / hp.iloc[0])
            if args.with_ruonia:
                paths.insert(4, "net_ruonia", net_ruo)
                paths.insert(5, "strategy_ruonia", rp / rp.iloc[0])
        paths.to_csv(out_dir / f"equity_{win}.csv")

        for name in ("mcftrr", "imoex", "ruonia"):
            m[f"{name}_net_pnl"] = float(paths[name].iloc[-1] - 1.0)
        win_metrics[win] = {"start": str(start.date()), "stop": str(stop.date()),
                            "n_days": int(len(idx)), **m}
        print(f"{win}: pnl={m['net_pnl']:+.2%} sharpe={m.get('sharpe', float('nan')):+.2f} "
              f"mdd={m['max_drawdown']:.2%} mcftrr={m['mcftrr_net_pnl']:+.2%} "
              f"ruonia={m['ruonia_net_pnl']:+.2%}", flush=True)

        def _lab(col: str, text: str) -> str:
            return f"{text} {float(paths[col].iloc[-1]) - 1.0:+.1%}"

        # цифры легенды стратегий = net_pnl метрик (включая первый бар окна);
        # у нормированных кривых итог отличается на доходность первого бара
        fig, ax = plt.subplots(figsize=(7.2, 3.4))
        ax.plot(paths.index, paths["strategy"], color="#1F77B4", lw=1.4,
                label=f"стратегия ({combo}) {m['net_pnl']:+.1%}")
        ax.plot(paths.index, paths["mcftrr"], color="#D62728", lw=1.0, ls="--",
                label=_lab("mcftrr", "MCFTRR (IMOEX полной доходности)"))
        ax.plot(paths.index, paths["imoex"], color="#7F7F7F", lw=0.9, ls="-.",
                label=_lab("imoex", "IMOEX (ценовой)"))
        ax.plot(paths.index, paths["ruonia"], color="#2CA02C", lw=1.0, ls=":",
                label=_lab("ruonia", "RUONIA"))
        ax.set_title(f"exp_{args.exp}, знаки {args.signs}, окно {win} "
                     f"{start.date()}..{stop.date()}")
        ax.set_ylabel("капитал, х от старта окна")
        ax.grid(True, axis="y")
        ax.legend(frameon=False, fontsize=8)
        for ext in ("pdf", "png"):
            fig.savefig(out_dir / f"fig_equity_{win}.{ext}")
        plt.close(fig)

        if args.book == "b2":
            # честный бэктест: та же книга за вычетом займа бумаг и полного
            # дивиденда шорта; базовая кривая (3 бп) рядом пунктиром
            fig, ax = plt.subplots(figsize=(7.2, 3.4))
            ax.plot(paths.index, paths["strategy_honest"], color="#1F77B4", lw=1.5,
                    label=f"честная стратегия ({combo} + заём 2% + полный "
                          f"дивиденд) {m['net_pnl_honest']:+.1%}")
            ax.plot(paths.index, paths["strategy"], color="#FF7F0E", lw=1.0,
                    ls="--",
                    label=f"стратегия только с комиссией 3 бп {m['net_pnl']:+.1%}")
            ax.plot(paths.index, paths["mcftrr"], color="#D62728", lw=1.0, ls="--",
                    label=_lab("mcftrr", "MCFTRR (IMOEX полной доходности)"))
            ax.plot(paths.index, paths["imoex"], color="#7F7F7F", lw=0.9, ls="-.",
                    label=_lab("imoex", "IMOEX (ценовой)"))
            ax.plot(paths.index, paths["ruonia"], color="#2CA02C", lw=1.0, ls=":",
                    label=_lab("ruonia", "RUONIA"))
            ax.set_title(f"exp_{args.exp}, знаки {args.signs}, окно {win} "
                         f"{start.date()}..{stop.date()}, честные издержки")
            ax.set_ylabel("капитал, х от старта окна")
            ax.grid(True, axis="y")
            ax.legend(frameon=False, fontsize=8)
            for ext in ("pdf", "png"):
                fig.savefig(out_dir / f"fig_net_honest_{win}.{ext}")
            plt.close(fig)

        if args.book == "b2" and args.with_ruonia:
            fig, ax = plt.subplots(figsize=(7.2, 3.4))
            ax.plot(paths.index, paths["strategy_ruonia"], color="#1F77B4", lw=1.5,
                    label=f"честная + свободные деньги в RUONIA "
                          f"{m['net_pnl_ruonia']:+.1%}")
            ax.plot(paths.index, paths["strategy_honest"], color="#FF7F0E", lw=1.0,
                    ls="--", label=f"честная без перекладки {m['net_pnl_honest']:+.1%}")
            ax.plot(paths.index, paths["mcftrr"], color="#D62728", lw=1.0, ls="--",
                    label=_lab("mcftrr", "MCFTRR (IMOEX полной доходности)"))
            ax.plot(paths.index, paths["imoex"], color="#7F7F7F", lw=0.9, ls="-.",
                    label=_lab("imoex", "IMOEX (ценовой)"))
            ax.plot(paths.index, paths["ruonia"], color="#2CA02C", lw=1.0, ls=":",
                    label=_lab("ruonia", "RUONIA"))
            ax.set_title(f"exp_{args.exp}, знаки {args.signs}, окно {win} "
                         f"{start.date()}..{stop.date()}, честные издержки, "
                         f"кэш в RUONIA (доля {m['cash_frac_mean']:.0%})")
            ax.set_ylabel("капитал, х от старта окна")
            ax.grid(True, axis="y")
            ax.legend(frameon=False, fontsize=8)
            for ext in ("pdf", "png"):
                fig.savefig(out_dir / f"fig_net_ruonia_{win}.{ext}")
            plt.close(fig)

    # --- сводка ------------------------------------------------------------------
    payload = {
        "exp": args.exp, "fitness": meta.get("fitness"),
        "book": args.book, "k": args.k, "n_drop": args.n_drop,
        "fee_bps": args.fee_bps, "signs": args.signs,
        "signal": "композит П-21: центрированный pct-ранг x знак / n; знаки "
                  + ("sign(rank_icir) на FIT 2014-2022, без look-ahead"
                     if args.signs == "fit" else "паспорта П-21 (rank_icir_val)"),
        "with_ruonia": bool(args.with_ruonia),
        "factors_dir": str(factors_dir), "panel_dir": args.panel,
        "partition": partition,
        "sim_stop": str(sim_stop.date()),
        "windows": win_metrics,
    }
    (out_dir / "metrics.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1))

    # --- свип по комиссии ------------------------------------------------------------
    if args.fee_sweep.strip():
        try:
            levels = [float(x) for x in args.fee_sweep.split(",") if x.strip()]
        except ValueError:
            raise SystemExit(f"--fee-sweep {args.fee_sweep!r}: нужны числа через запятую")
        sweep: dict[str, dict] = {}
        for bps in levels:
            f = bps * 1e-4
            for win, (start, stop) in windows.items():
                panel_win = panel if stop >= sim_stop else panel[begin_lv <= stop]
                if args.book == "b1":
                    sim = simulate_topk_dropout(comp, panel_win, sim_start=start,
                                                k=args.k, n_drop=args.n_drop, fee=f)
                    net = sim["net"]
                    turn = float(sim.get("turnover_ann", float("nan")))
                else:
                    from factor_portfolio.beta_neutral import simulate_beta_neutral
                    res = simulate_beta_neutral(comp, panel_win, sim_start=start,
                                                sim_stop=stop, top_k=args.k,
                                                n_drop=args.n_drop, fee=f)
                    net = res.net
                    turn = float(res.metrics.get("turnover_ann", float("nan")))
                path = (1.0 + net).cumprod().to_numpy()
                n_days = max(len(path), 1)
                peak = np.maximum.accumulate(path) if len(path) else np.array([1.0])
                sweep[f"{win}@{bps:g}bp"] = {
                    "window": win, "fee_bps": bps,
                    "net_pnl": float(path[-1] - 1.0) if len(path) else float("nan"),
                    "cagr": float(path[-1] ** (ANNUAL_BARS / n_days) - 1.0) if len(path) else float("nan"),
                    "sharpe": (float(net.mean() / net.std(ddof=1) * np.sqrt(ANNUAL_BARS))
                               if float(net.std(ddof=1)) > 0 else float("nan")),
                    "max_drawdown": float((1.0 - path / peak).max()) if len(path) else float("nan"),
                    "turnover_ann": turn,
                }
        (out_dir / "fee_sweep.json").write_text(
            json.dumps({"book": args.book, "k": args.k, "n_drop": args.n_drop,
                        "levels_bps": levels, "rows": sweep},
                       ensure_ascii=False, indent=1))
        sw = pd.DataFrame.from_dict(sweep, orient="index")
        sw.index.name = "window@fee"
        sw.to_csv(out_dir / "fee_sweep.csv", float_format="%.6g")
        print("свип по комиссии:")
        for key, row in sweep.items():
            print(f"  {key:28s} pnl={row['net_pnl']:+8.2%} sharpe={row['sharpe']:+6.2f} "
                  f"mdd={row['max_drawdown']:6.2%} оборот={row['turnover_ann']:8.1f}")
    cols = ["start", "stop", "n_days", "net_pnl", "net_pnl_honest",
            "net_pnl_ruonia", "cagr", "cagr_honest", "cagr_ruonia",
            "sharpe", "sharpe_honest", "sharpe_ruonia",
            "sortino", "sortino_honest", "sortino_ruonia",
            "calmar", "calmar_honest", "calmar_ruonia",
            "max_drawdown", "max_drawdown_honest", "max_drawdown_ruonia",
            "ulcer", "ulcer_honest", "ulcer_ruonia",
            "martin", "martin_honest", "martin_ruonia",
            "short_carry_ann", "short_div_ann", "cash_frac_mean",
            "ruonia_gain_ann", "turnover_ann",
            "mcftrr_net_pnl", "imoex_net_pnl", "ruonia_net_pnl"]
    df = pd.DataFrame.from_dict(win_metrics, orient="index")
    df = df.reindex(columns=[c for c in cols if c in df.columns])
    df.index.name = "window"
    df.to_csv(out_dir / "metrics.csv", float_format="%.6g")
    print(f"выход: {out_dir} (metrics.json, metrics.csv, equity_*.csv, "
          f"fig_equity_*.pdf|png)", flush=True)


if __name__ == "__main__":
    main()
