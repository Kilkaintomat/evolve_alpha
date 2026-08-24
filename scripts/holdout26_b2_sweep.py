#!/usr/bin/env python
"""Сетка бэктестов B2 смеси П-21: окна x k=[2,3,5,10,15] x n_drop=[1,2,5].

Зеркало scripts/holdout26_b1_sweep.py для книги B2 (beta_neutral.simulate_beta_neutral)
на той же панели data/panel_holdout_202603_202607. Окна:

- full:    2014-01-01..2026-07-31 (train+val+test);
- val:     2023-01-01..2024-12-31;
- w202501: 2025-01-01..2026-07-31 (= партиция test на этой панели);
- w202601: 2026-01-01..2026-07-31;
- w202603: 2026-03-01..2026-07-31 (окно отчёта).

Сеты: --exp N (selected-факторы эксперимента) или --set a158|a448 (бенчмарк-пул
сидов; композит готовым из experiments/holdout26_pools/, пишет
scripts/pool_composites.py; выход в sweep/pool_<set>/, холдаут-лок и паритет
не применяются).

k здесь это имена НА КАЖДУЮ ногу (top-k длинных и bottom-k коротких), n_drop -
максимум выходов с каждой стороны за бар. k=1 в сетке нет: с двумя именами в книге
совместная проекция на ортодополнение {1, beta} вырождается в ноль почти всегда.

Сигнал один: композит стадии 3 (П-21). Кэш композита в
experiments/holdout26_b2/sweep/exp_NN/composite_p21.parquet; повторный запуск
пересчёт факторов пропускает, новые комбинации сливаются со старыми.

Панель передаётся ПОЛНОЙ, без прогрев-срезов: гейт вселенной MIN_HISTORY_BARS=250
и окно беты 250 баров (min 125, shift(1)) считаются внутри переданной панели.

Паритетный гейт: k=10/n_drop=1 на w202603 обязан воспроизвести
experiments/holdout26_b2/exp_NN/daily_p21.csv (allclose по equity).

Выход: experiments/holdout26_b2/sweep/
  exp_NN/composite_p21.parquet   кэш композита
  exp_NN/equity_<win>.csv        equity всех комбинаций (колонки k2n1..k15n5)
  exp_NN/metrics.json            метрики всех окон и комбинаций, включая
                                 realized_beta и разложение по ногам
  benchmarks_<win>.csv|.json     MCFTRR/IMOEX/RUONIA дневные ряды и метрики окна

Окружение прогона восстанавливается из run_meta.json жёстко, по одному
эксперименту на процесс:

    PYTHONPATH=src .venv/bin/python scripts/holdout26_b2_sweep.py --exp 22
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PANEL_DIR = ROOT / "data" / "panel_holdout_202603_202607"
OUT_ROOT = ROOT / "experiments" / "holdout26_b2"
SWEEP_ROOT = OUT_ROOT / "sweep"
POOLS_DIR = ROOT / "experiments" / "holdout26_pools"
SIM_STOP = "2026-07-31"
WINDOWS = {"full": ("2014-01-01", SIM_STOP),
           "val": ("2023-01-01", "2024-12-31"),
           "w202501": ("2025-01-01", SIM_STOP),
           "w202601": ("2026-01-01", SIM_STOP),
           "w202603": ("2026-03-01", SIM_STOP)}
KS = (2, 3, 5, 10, 15)
NDROPS = (1, 2, 5)


def _rel(path: Path) -> str:
    """Путь относительно корня репозитория, если он внутри него."""
    try:
        return str(Path(path).resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def _bootstrap_env(exp: int | None) -> dict:
    """ALPHA_* прогона до импорта foundation; панель принудительно holdout-каталог.

    Для пула (exp is None) окружение дефолтное: композит уже посчитан снаружи,
    свипу нужны только панель и партиция.
    """
    meta = {}
    if exp is not None:
        meta = json.loads(
            (ROOT / "experiments" / f"exp_{exp}" / "run_meta.json").read_text())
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
    return meta


def _sign(rec: dict) -> float:
    for key in ("rank_icir_val", "rank_ic"):
        v = rec.get(key)
        if v is not None and v == v:
            return 1.0 if float(v) >= 0 else -1.0
    return 1.0


def _load_selected(exp: int) -> dict[str, dict]:
    base = ROOT / "experiments" / f"exp_{exp}" / "selected"
    out = {}
    for d in sorted(base.iterdir()):
        if not d.is_dir() or not (d / "factor.py").exists():
            continue
        out[d.name] = {
            "code": (d / "factor.py").read_text(),
            "metrics": json.loads((d / "metrics.json").read_text()),
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, default=None,
                    help="эксперимент (selected-факторы)")
    ap.add_argument("--set", dest="pool", choices=("a158", "a448"), default=None,
                    help="бенчмарк-пул вместо эксперимента")
    ap.add_argument("--ks", default=",".join(map(str, KS)),
                    help="список k через запятую; результат сливается с прежним")
    ap.add_argument("--ndrops", default=",".join(map(str, NDROPS)),
                    help="список n_drop через запятую")
    ap.add_argument("--windows", default=",".join(WINDOWS),
                    help="какие окна считать (через запятую)")
    ap.add_argument("--signs", choices=("val", "fit"), default="val",
                    help="val: знаки паспорта П-21 (выход sweep/); fit: знаки "
                         "с FIT 2014-2022 без look-ahead (выход sweep_fit/, "
                         "композиты готовит scripts/pool_composites_fit.py)")
    args = ap.parse_args()
    if (args.exp is None) == (args.pool is None):
        ap.error("нужен ровно один из --exp / --set")
    ks = tuple(int(x) for x in args.ks.split(","))
    ndrops = tuple(int(x) for x in args.ndrops.split(","))
    windows = {w: WINDOWS[w] for w in args.windows.split(",")}
    sweep_root = SWEEP_ROOT if args.signs == "val" else OUT_ROOT / "sweep_fit"
    sweep_root.mkdir(parents=True, exist_ok=True)

    meta = _bootstrap_env(args.exp)
    sys.path.insert(0, str(ROOT / "src"))
    helper_dir = os.environ.get("ALPHA_HELPER_DIR")
    if helper_dir:
        sys.path.insert(0, helper_dir)

    import numpy as np
    import pandas as pd
    from foundation.holdout_lock import require_unlocked
    from foundation.panel_loader import load_panel, load_benchmark
    from foundation.market_series import ruonia_daily_rate
    from foundation.scoring import sharpe_from_returns, calmar_from_path
    from factor_portfolio.beta_neutral import simulate_beta_neutral

    set_name = f"exp_{args.exp}" if args.exp is not None else f"pool_{args.pool}"
    if args.exp is not None:
        require_unlocked(args.exp)
    out_dir = sweep_root / set_name
    out_dir.mkdir(parents=True, exist_ok=True)

    panel = load_panel("train_val_test")
    cut = panel.index.get_level_values("begin") <= pd.Timestamp(SIM_STOP)
    panel = panel[cut]
    bars = panel.index.get_level_values("begin").unique().sort_values()
    print(f"{set_name}: панель {bars[0].date()}..{bars[-1].date()}, {len(bars)} баров",
          flush=True)

    if args.pool is not None:
        tag = "composite_p21" if args.signs == "val" else "composite_p21fit"
        cache = POOLS_DIR / f"{tag}_{args.pool}.parquet"
        comp = pd.read_parquet(cache)
        comp.index = pd.to_datetime(comp.index)
        print(f"композит пула: {cache.name}, {comp.shape}", flush=True)
    elif args.signs == "fit":
        cache = out_dir / "composite_p21fit.parquet"
        if not cache.exists():
            raise SystemExit(f"нет {cache}: сначала scripts/pool_composites_fit.py")
        comp = pd.read_parquet(cache)
        comp.index = pd.to_datetime(comp.index)
        print(f"композит fit из кэша: {cache.name}, {comp.shape}", flush=True)
    elif (out_dir / "composite_p21.parquet").exists():
        cache = out_dir / "composite_p21.parquet"
        comp = pd.read_parquet(cache)
        comp.index = pd.to_datetime(comp.index)
        print(f"композит из кэша: {cache.name}, {comp.shape}", flush=True)
    else:
        cache = out_dir / "composite_p21.parquet"
        selected = _load_selected(args.exp)
        n = len(selected)
        print(f"selected-факторов: {n}, считаю композит П-21", flush=True)

        def _factor_wide(code: str) -> pd.DataFrame:
            ns: dict = {}
            exec(compile(code, "<factor>", "exec"), ns)
            F = ns["entrypoint"](panel)
            F = F.unstack("secid") if isinstance(F, pd.Series) else F
            return F.astype(float)

        comp = None
        for i, (fid, rec) in enumerate(selected.items(), 1):
            r = _factor_wide(rec["code"]).rank(axis=1, pct=True)
            term = (r.sub(r.mean(axis=1), axis=0)) * (_sign(rec["metrics"]) / n)
            comp = term if comp is None else comp.add(term, fill_value=0.0)
            if i % 25 == 0 or i == n:
                print(f"  факторы: {i}/{n}", flush=True)
        comp.to_parquet(cache)
        print(f"кэш записан: {cache.name}", flush=True)

    ruo_full = ruonia_daily_rate(panel)

    def _ulcer(path: pd.Series) -> float:
        peak = path.cummax()
        dd = path / peak - 1.0
        return float(np.sqrt((dd * dd).mean()))

    # прежние результаты подхватываются и дополняются
    old_payload = {}
    if (out_dir / "metrics.json").exists():
        old_payload = json.loads((out_dir / "metrics.json").read_text())

    all_metrics: dict[str, dict] = dict(old_payload.get("windows") or {})
    for win, (start, stop) in windows.items():
        eq_path = out_dir / f"equity_{win}.csv"
        equity_cols: dict[str, pd.Series] = {}
        if eq_path.exists():
            old_eq = pd.read_csv(eq_path, index_col=0, parse_dates=True)
            equity_cols = {c: old_eq[c] for c in old_eq.columns}
        win_metrics: dict[str, dict] = dict(
            (all_metrics.get(win) or {}).get("combos") or {})
        for k in ks:
            for nd in ndrops:
                res = simulate_beta_neutral(comp, panel, sim_start=start,
                                            sim_stop=stop, top_k=k, n_drop=nd)
                tag = f"k{k}n{nd}"
                net = res.net
                path = (1.0 + net).cumprod()
                equity_cols[tag] = path
                n_days = len(net)
                cagr = float(path.iloc[-1] ** (252.0 / n_days) - 1.0)
                ulcer = _ulcer(path)
                ruo_win = ruo_full.reindex(net.index).fillna(0.0).copy()
                ruo_win.iloc[0] = 0.0
                ruonia_cagr = float(np.prod(1.0 + ruo_win.to_numpy())
                                    ** (252.0 / n_days) - 1.0)
                m = {
                    "net_pnl": float(path.iloc[-1] - 1.0),
                    "cagr": cagr,
                    "max_drawdown": float((1.0 - path / path.cummax()).max()),
                    "sharpe": float(sharpe_from_returns(net.to_numpy())),
                    "calmar": float(calmar_from_path(path.to_numpy())),
                    "ulcer": ulcer,
                    "ruonia_cagr": ruonia_cagr,
                    "martin": float((cagr - ruonia_cagr) / max(ulcer, 1e-3)),
                }
                for kk, v in res.metrics.items():
                    if kk not in m and isinstance(v, (int, float, np.floating)):
                        m[f"b2_{kk}"] = float(v)
                win_metrics[tag] = m
                print(f"  {win} {tag}: pnl={m['net_pnl']:+.2%} sharpe={m['sharpe']:+.2f} "
                      f"mdd={m['max_drawdown']:.2%} beta={m['b2_realized_beta']:+.3f} "
                      f"turn={m['b2_turnover_ann']:.1f}", flush=True)
        pd.DataFrame(equity_cols).to_csv(eq_path)
        all_metrics[win] = {"start": start, "stop": stop,
                            "n_days": int(len(next(iter(equity_cols.values())))),
                            "combos": win_metrics}

    # Паритетный гейт с отчётом: k10n1 на w202603 против exp_NN/daily_p21.csv
    # (только для знаков паспорта: отчёт торговал их, fit-композит другой ряд)
    ref_path = OUT_ROOT / set_name / "daily_p21.csv"
    if args.signs == "val" and args.exp is not None and ref_path.exists():
        ref = pd.read_csv(ref_path, index_col=0, parse_dates=True)["equity"]
        got = pd.read_csv(out_dir / "equity_w202603.csv", index_col=0,
                          parse_dates=True)["k10n1"]
        same = bool(np.allclose(ref.to_numpy(), got.reindex(ref.index).to_numpy(),
                                rtol=1e-10, atol=1e-12))
        print(f"паритет k10n1 w202603 vs daily_p21.csv: "
              f"{'OK' if same else 'РАСХОЖДЕНИЕ'}", flush=True)
        all_metrics["parity_k10n1_w202603"] = same

    payload = {
        "set": set_name,
        "exp": args.exp,
        "fitness": meta.get("fitness"),
        "fitness_book": meta.get("fitness_book"),
        "signs": args.signs,
        "signal": ("центрированный pct-ранг x sign(rank_icir на FIT 2014-2022)"
                   "/n, без look-ahead" if args.signs == "fit" else
                   "композит пула сидов: центрированный pct-ранг x "
                   "sign(rank_icir_val на VAL)/n (scripts/pool_composites.py)"
                   if args.pool is not None else
                   "композит стадии 3 (П-21): центрированный pct-ранг x "
                   "sign(rank_icir_val)/n, знаки заморожены"),
        "book": "B2 бета-нейтральная (beta_neutral): хвосты top-k/bottom-k с drop-n, "
                "гросс 1, потолок 20%, комиссия 3 бп за сторону, без займа шорта, "
                "исполнение close t+1; k имён на КАЖДУЮ ногу",
        "panel_dir": _rel(PANEL_DIR),
        "grid": {"k": sorted({int(t[1:].split("n")[0])
                              for w in all_metrics.values()
                              if isinstance(w, dict)
                              for t in (w.get("combos") or {})}),
                 "n_drop": sorted({int(t.split("n")[1])
                                   for w in all_metrics.values()
                                   if isinstance(w, dict)
                                   for t in (w.get("combos") or {})})},
        "windows": all_metrics,
    }
    (out_dir / "metrics.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1))

    # Бенчмарки всех окон (пишутся при каждом прогоне, идемпотентно)
    def _bench_metrics(ret: pd.Series) -> dict:
        path = (1.0 + ret).cumprod()
        peak = path.cummax()
        neg = ret[ret < 0.0]
        sortino = (float(ret.mean() / neg.std(ddof=1) * np.sqrt(252.0))
                   if len(neg) > 2 and float(neg.std(ddof=1)) > 0 else float("nan"))
        return {
            "net_pnl": float(path.iloc[-1] - 1.0),
            "cagr": float(path.iloc[-1] ** (252.0 / len(path)) - 1.0),
            "max_drawdown": float((1.0 - path / peak).max()),
            "sharpe": float(sharpe_from_returns(ret.to_numpy())),
            "sortino": sortino,
            "calmar": float(calmar_from_path(path.to_numpy())),
        }

    mcftrr_full = load_benchmark("train_val_test")
    imoex_full = panel["imoex"].groupby(level="begin").first()
    for win, (start, stop) in windows.items():
        idx = comp.index[(comp.index >= pd.Timestamp(start))
                         & (comp.index <= pd.Timestamp(stop))]
        mcftrr_ret = mcftrr_full.reindex(idx).pct_change().fillna(0.0)
        imoex_ret = imoex_full.reindex(idx).pct_change().fillna(0.0)
        ruo = ruo_full.reindex(idx).fillna(0.0).copy()
        ruo.iloc[0] = 0.0
        bench = pd.DataFrame({"mcftrr_ret": mcftrr_ret, "imoex_ret": imoex_ret,
                              "ruonia_ret": ruo})
        bench.to_csv(sweep_root / f"benchmarks_{win}.csv")
        bm = {name: _bench_metrics(bench[col])
              for name, col in (("mcftrr", "mcftrr_ret"), ("imoex", "imoex_ret"),
                                ("ruonia", "ruonia_ret"))}
        bm["window"] = f"{start}..{stop}"
        (sweep_root / f"benchmarks_{win}.json").write_text(
            json.dumps(bm, ensure_ascii=False, indent=1))
        print(f"бенчмарки {win}: mcftrr={bm['mcftrr']['net_pnl']:+.2%} "
              f"imoex={bm['imoex']['net_pnl']:+.2%} "
              f"ruonia={bm['ruonia']['net_pnl']:+.2%}", flush=True)


if __name__ == "__main__":
    main()
