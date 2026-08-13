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
    ap.add_argument("--windows", default=DEF_WINDOWS,
                    help="окна через запятую; только val не требует холдаута")
    ap.add_argument("--signs", choices=("fit", "val"), default="fit",
                    help="fit: sign(rank_icir) на 2014-2022 без look-ahead (дефолт); "
                         "val: знаки паспорта П-21")
    ap.add_argument("--out", default=None,
                    help="куда писать (дефолт experiments/exp_<N>/backtest)")
    args = ap.parse_args()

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
    fee = args.fee_bps * 1e-4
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
                                        n_drop=args.n_drop)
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
        paths.to_csv(out_dir / f"equity_{win}.csv")

        for name in ("mcftrr", "imoex", "ruonia"):
            m[f"{name}_net_pnl"] = float(paths[name].iloc[-1] - 1.0)
        win_metrics[win] = {"start": str(start.date()), "stop": str(stop.date()),
                            "n_days": int(len(idx)), **m}
        print(f"{win}: pnl={m['net_pnl']:+.2%} sharpe={m.get('sharpe', float('nan')):+.2f} "
              f"mdd={m['max_drawdown']:.2%} mcftrr={m['mcftrr_net_pnl']:+.2%} "
              f"ruonia={m['ruonia_net_pnl']:+.2%}", flush=True)

        fig, ax = plt.subplots(figsize=(7.2, 3.4))
        ax.plot(paths.index, paths["strategy"], color="#2F6DA3", lw=1.4,
                label=f"стратегия ({combo})")
        ax.plot(paths.index, paths["mcftrr"], color="#7A1F12", lw=1.0,
                label="MCFTRR (IMOEX полной доходности)")
        ax.plot(paths.index, paths["imoex"], color="#1F3A6E", lw=0.9, ls="--",
                label="IMOEX (ценовой)")
        ax.plot(paths.index, paths["ruonia"], color="#1E5631", lw=1.0,
                label="RUONIA")
        ax.set_title(f"exp_{args.exp}, знаки {args.signs}, окно {win} "
                     f"{start.date()}..{stop.date()}")
        ax.set_ylabel("капитал, х от старта окна")
        ax.grid(True, axis="y")
        ax.legend(frameon=False, fontsize=8)
        for ext in ("pdf", "png"):
            fig.savefig(out_dir / f"fig_equity_{win}.{ext}")
        plt.close(fig)

    # --- сводка ------------------------------------------------------------------
    payload = {
        "exp": args.exp, "fitness": meta.get("fitness"),
        "book": args.book, "k": args.k, "n_drop": args.n_drop,
        "fee_bps": args.fee_bps, "signs": args.signs,
        "signal": "композит П-21: центрированный pct-ранг x знак / n; знаки "
                  + ("sign(rank_icir) на FIT 2014-2022, без look-ahead"
                     if args.signs == "fit" else "паспорта П-21 (rank_icir_val)"),
        "factors_dir": str(factors_dir), "panel_dir": args.panel,
        "partition": partition,
        "sim_stop": str(sim_stop.date()),
        "windows": win_metrics,
    }
    (out_dir / "metrics.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1))
    cols = ["start", "stop", "n_days", "net_pnl", "cagr", "sharpe", "sortino",
            "calmar", "max_drawdown", "ulcer", "martin", "turnover_ann",
            "mcftrr_net_pnl", "imoex_net_pnl", "ruonia_net_pnl"]
    df = pd.DataFrame.from_dict(win_metrics, orient="index")
    df = df.reindex(columns=[c for c in cols if c in df.columns])
    df.index.name = "window"
    df.to_csv(out_dir / "metrics.csv", float_format="%.6g")
    print(f"выход: {out_dir} (metrics.json, metrics.csv, equity_*.csv, "
          f"fig_equity_*.pdf|png)", flush=True)


if __name__ == "__main__":
    main()
