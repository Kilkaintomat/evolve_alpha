#!/usr/bin/env python
"""B1 top-k=10/drop-1 бэктест ВСЕХ selected-факторов экспа на окне март-июль 2026.

Панель: отдельный каталог data/panel_holdout_202603_202607 (расширение до 2026-07-31,
собран из data/1_day_ticker_data_ext202607.zip; основная data/panel не тронута).

Две смеси на эксперимент, обе через одну книгу:

- p21: композит стадии 3 (П-21) — перцентильный ранг по кросс-секции, центрирование
  по бару, знак фактора из замороженного selected/<fid>/metrics.json
  (sign(rank_icir_val), фолбэк sign(rank_ic)), равный вес. Знаки НЕ пересчитываются.
- nosign: rank_blend из scripts/plot_tk_mix.py (смесь на fig_growth_compare_*) —
  среднее перцентильных рангов без знаков и без центрирования.

Книга: simulate_topk_dropout (механика qlib TopkDropoutStrategy), k=10, n_drop=1,
комиссия 3 бп, исполнение по close на следующем баре (лаг внутри симулятора), кэш
ставку не зарабатывает.

Дополнительно пишутся equity каждого фактора по отдельности на том же окне
(factor_equity.csv, сырой фактор без знака — как одиночные кривые на
fig_growth_compare_*) и бенчмарки: MCFTRR (полная доходность, сопоставим с книгой),
IMOEX (ценовой, без дивидендов, справочно) и RUONIA. Начисление RUONIA на первом
баре окна занулено: книга в этот бар только входит, IMOEX/MCFTRR тоже стартуют с
нуля, поэтому все ряды накапливают одинаковое число доходностей. Метрики
бенчмарков считаются здесь же (benchmarks_metrics.json) теми же формулами, что у
книги.

Окружение прогона (ALPHA_*, helper) восстанавливается из run_meta.json жёстко
(переменные шелла НЕ перебивают паспорт), поэтому по одному эксперименту на процесс:

    PYTHONPATH=src .venv/bin/python scripts/holdout26_b1_selected.py --exp 22
    PYTHONPATH=src .venv/bin/python scripts/holdout26_b1_selected.py --exp 22 --parity

--parity: гейт воспроизводимости. Для первых N=3 факторов selected вызывается
validate() контракта на фитнес-панели НОВОГО каталога и сравнивается с замороженным
selected/<fid>/metrics.json (pnl, calmar, mdd). Совпадение подтверждает паритет
панели, бутстрап helper и воспроизводимость фактора.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PANEL_DIR = ROOT / "data" / "panel_holdout_202603_202607"
OUT_ROOT = ROOT / "experiments" / "holdout26_b1"
SIM_START = "2026-03-01"
SIM_STOP = "2026-07-31"
TK = dict(k=10, n_drop=1, fee=3e-4)
# срез панели для дешёвых пофакторных симуляций. Прогрев обязан покрывать не
# только 60-барные окна ADV, но и гейт вселенной MIN_HISTORY_BARS=250:
# universe.py считает историю имени как listed.cumsum() ВНУТРИ переданной
# панели, и срез обнуляет счётчик. Прежний срез 2025-06-01 давал к 2026-03-01
# только ~187 баров, вселенная пустела и 256 из 262 факторов exp_24 стояли в
# кэше до 2026-05-27 (дефект фигур growth_compare_* ревизии 2, найден 08-04).
# 2024-06-01 даёт ~440 баров к старту окна.
FACTOR_SIM_WARMUP_START = "2024-06-01"


def _bootstrap_env(exp: int) -> dict:
    """ALPHA_* прогона до импорта foundation; панель принудительно holdout-каталог.

    Жёсткое присваивание: переменная шелла не может тихо перебить паспорт прогона
    (universe.py читает ALPHA_* на импорте, подмена не оставила бы следа в выходе).
    """
    meta = json.loads((ROOT / "experiments" / f"exp_{exp}" / "run_meta.json").read_text())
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
    """Знак фактора как в run_stage3: rank_icir_val, фолбэк rank_ic."""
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
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--parity", action="store_true")
    ap.add_argument("--parity-n", type=int, default=3)
    ap.add_argument("--skip-factor-equity", action="store_true",
                    help="не считать пофакторные симуляции (только смеси и бенчмарки)")
    args = ap.parse_args()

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
    from factor_portfolio.topk_sim import simulate_topk_dropout

    require_unlocked(args.exp)
    selected = _load_selected(args.exp)
    print(f"exp_{args.exp}: {len(selected)} selected-факторов, "
          f"панель {os.environ['ALPHA_PANEL_DIR']}", flush=True)

    def _entrypoint(code: str):
        ns: dict = {}
        exec(compile(code, "<factor>", "exec"), ns)
        return ns["entrypoint"]

    def _factor_wide(code: str, panel: pd.DataFrame) -> pd.DataFrame:
        F = _entrypoint(code)(panel)
        F = F.unstack("secid") if isinstance(F, pd.Series) else F
        return F.astype(float)

    if args.parity:
        # validate() контракта на фитнес-панели нового каталога против замороженных метрик
        import importlib
        val_mod = importlib.import_module("validate")
        fit_part = os.environ.get("ALPHA_FITNESS_PARTITION", "train")
        panel = load_panel(fit_part, include_warmup=True)
        fitness_end = os.environ.get("ALPHA_FITNESS_END", "").strip()
        if fitness_end:
            panel = panel[panel.index.get_level_values("begin")
                          <= pd.Timestamp(fitness_end)]
        keys = ("net_pnl", "calmar", "mdd")   # sharpe/sortino в замороженных метриках
        # считались до правки 07-30 (с вычетом RUONIA), сравнивать нельзя
        bad = 0
        for fid in list(selected)[: args.parity_n]:
            F = _factor_wide(selected[fid]["code"], panel)
            got = val_mod.validate(panel, F)
            ref = selected[fid]["metrics"]
            row = []
            for k in keys:
                a, b = float(got.get(k, np.nan)), float(ref.get(k, np.nan))
                ok = np.isclose(a, b, rtol=1e-6, atol=1e-9)
                bad += not ok
                row.append(f"{k}: {a:+.6f} vs {b:+.6f} {'OK' if ok else 'РАСХОЖДЕНИЕ'}")
            print(f"  {fid}: " + "; ".join(row))
        raise SystemExit(1 if bad else 0)

    panel = load_panel("train_val_test")
    cut = panel.index.get_level_values("begin") <= pd.Timestamp(SIM_STOP)
    panel = panel[cut]
    bars = panel.index.get_level_values("begin").unique().sort_values()
    print(f"панель: {bars[0].date()}..{bars[-1].date()}, {len(bars)} баров", flush=True)
    # укороченная панель для пофакторных симуляций: тот же результат на окне,
    # но без прогона книги через 2013-2025
    warm_cut = panel.index.get_level_values("begin") >= pd.Timestamp(FACTOR_SIM_WARMUP_START)
    panel_short = panel[warm_cut]

    comp_p21 = None
    comp_nosign = None
    factor_eq: dict[str, pd.Series] = {}
    n = len(selected)
    for i, (fid, rec) in enumerate(selected.items(), 1):
        F = _factor_wide(rec["code"], panel)
        r = F.rank(axis=1, pct=True)
        # П-21 (run_stage3._composite_on_panel): центрированный ранг со знаком
        term = (r.sub(r.mean(axis=1), axis=0)) * (_sign(rec["metrics"]) / n)
        comp_p21 = term if comp_p21 is None else comp_p21.add(term, fill_value=0.0)
        # rank_blend (plot_tk_mix): средний ранг без знака и центрирования
        term_ns = r / n
        comp_nosign = term_ns if comp_nosign is None else comp_nosign.add(term_ns, fill_value=0.0)
        if not args.skip_factor_equity:
            sim_f = simulate_topk_dropout(F[F.index >= pd.Timestamp(FACTOR_SIM_WARMUP_START)],
                                          panel_short, sim_start=SIM_START, **TK)
            factor_eq[fid] = sim_f["equity"]
        if i % 25 == 0 or i == n:
            print(f"  факторы: {i}/{n}", flush=True)

    out_dir = OUT_ROOT / f"exp_{args.exp}"
    out_dir.mkdir(parents=True, exist_ok=True)

    ruo_full = ruonia_daily_rate(panel)

    def _mix_result(comp: pd.DataFrame, tag: str) -> tuple[pd.DataFrame, dict]:
        sim = simulate_topk_dropout(comp, panel, sim_start=SIM_START, **TK)
        daily = pd.DataFrame({"net": sim["net"], "equity": sim["equity"],
                              "invested": sim["invested"]})
        daily.to_csv(out_dir / f"daily_{tag}.csv")
        metrics = {k: float(v) for k, v in sim.items()
                   if isinstance(v, (int, float, np.floating))}
        # RUONIA без начисления первого бара (симметрия с книгой): пересчёт
        # ruonia_cagr и Martin поверх сырых метрик симулятора
        ruo_win = ruo_full.reindex(daily.index).fillna(0.0).copy()
        ruo_win.iloc[0] = 0.0
        n_days = len(daily)
        ruonia_cagr = float(np.prod(1.0 + ruo_win.to_numpy()) ** (252.0 / n_days) - 1.0)
        metrics["ruonia_cagr"] = ruonia_cagr
        metrics["martin"] = float((metrics["cagr"] - ruonia_cagr)
                                  / max(metrics["ulcer"], 1e-3))
        return daily, metrics

    daily_p21, metrics_p21 = _mix_result(comp_p21, "p21")
    daily_nosign, metrics_nosign = _mix_result(comp_nosign, "nosign")

    # Паритетный гейт пересчёта: p21 обязан воспроизвести старый daily.csv побайтно
    old_daily = out_dir / "daily.csv"
    if old_daily.exists():
        same = old_daily.read_text() == (out_dir / "daily_p21.csv").read_text()
        print(f"паритет daily_p21.csv vs daily.csv: {'OK' if same else 'РАСХОЖДЕНИЕ'}",
              flush=True)

    if factor_eq:
        pd.DataFrame(factor_eq).to_csv(out_dir / "factor_equity.csv")

    # Бенчмарки того же окна: MCFTRR (полная доходность), IMOEX (ценовой), RUONIA
    win = daily_p21.index
    mcftrr = load_benchmark("train_val_test").reindex(win)
    mcftrr_ret = mcftrr.pct_change().fillna(0.0)
    imoex = panel["imoex"].groupby(level="begin").first().reindex(win)
    imoex_ret = imoex.pct_change().fillna(0.0)
    ruo = ruo_full.reindex(win).fillna(0.0).copy()
    ruo.iloc[0] = 0.0   # книга и индексы в первый бар ещё ничего не заработали
    bench = pd.DataFrame({"mcftrr_ret": mcftrr_ret, "imoex_ret": imoex_ret,
                          "ruonia_ret": ruo})
    bench.to_csv(out_dir / "benchmarks_daily.csv")

    def _bench_metrics(ret: pd.Series) -> dict:
        """Метрики бенчмарка теми же формулами, что у книги (topk_sim/scoring)."""
        path = (1.0 + ret).cumprod()
        peak = path.cummax()
        n_days = len(path)
        neg = ret[ret < 0.0]
        sortino = (float(ret.mean() / neg.std(ddof=1) * np.sqrt(252.0))
                   if len(neg) > 2 and float(neg.std(ddof=1)) > 0 else float("nan"))
        return {
            "net_pnl": float(path.iloc[-1] - 1.0),
            "cagr": float(path.iloc[-1] ** (252.0 / n_days) - 1.0),
            "max_drawdown": float((1.0 - path / peak).max()),
            "sharpe": float(sharpe_from_returns(ret.to_numpy())),
            "sortino": sortino,
            "calmar": float(calmar_from_path(path.to_numpy())),
        }

    bench_metrics = {
        "mcftrr": _bench_metrics(mcftrr_ret),
        "imoex": _bench_metrics(imoex_ret),
        "ruonia": _bench_metrics(ruo),
        "note": "MCFTRR полная доходность (сопоставим с книгой, дивиденды в panel['ret']);"
                " IMOEX ценовой, без дивидендов, справочно; RUONIA без начисления"
                " первого бара окна. Формулы те же, что у книги: сырой Sharpe"
                " (ddof=0), Sortino ddof=1, CAGR^(252/n), Calmar с полом MDD 0.01.",
        "window": f"{SIM_START}..{SIM_STOP}",
    }
    (out_dir / "benchmarks_metrics.json").write_text(
        json.dumps(bench_metrics, ensure_ascii=False, indent=1))

    payload = {
        "exp": args.exp,
        "fitness": meta.get("fitness"),
        "book": "B1 long-only top-k/drop-n (qlib TopkDropoutStrategy), "
                "k=10, n_drop=1, fee=3bp, кэш без ставки, исполнение close t+1",
        "window": f"{SIM_START}..{SIM_STOP}",
        "n_factors": n,
        "panel_dir": str(PANEL_DIR),
        "ruonia_note": "ruonia_cagr и martin пересчитаны по RUONIA без начисления "
                       "первого бара окна (в сыром выходе симулятора первый бар нёс "
                       "3 календарных дня от 2026-02-27)",
        "mixes": {
            "p21": {
                "signal": "композит стадии 3 (П-21): центрированный pct-ранг x "
                          "sign(rank_icir_val)/n",
                "signs_source": "selected/<fid>/metrics.json (rank_icir_val, "
                                "фолбэк rank_ic), заморожены",
                "metrics": metrics_p21,
                "signs": {fid: _sign(rec["metrics"]) for fid, rec in selected.items()},
            },
            "nosign": {
                "signal": "rank_blend (plot_tk_mix, смесь fig_growth_compare_*): "
                          "средний pct-ранг без знаков",
                "metrics": metrics_nosign,
            },
        },
    }
    (out_dir / "metrics.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1))

    for tag, m in (("p21", metrics_p21), ("nosign", metrics_nosign)):
        print(f"exp_{args.exp} {tag} {SIM_START}..{SIM_STOP}: pnl={m['net_pnl']:+.2%} "
              f"sharpe={m['sharpe']:+.2f} calmar={m['calmar']:+.2f} "
              f"mdd={m['max_drawdown']:.2%} sortino={m['sortino']:+.2f} "
              f"cagr={m['cagr']:+.2%} martin={m['martin']:+.2f}", flush=True)
    for name in ("mcftrr", "imoex", "ruonia"):
        b = bench_metrics[name]
        print(f"  {name}: pnl={b['net_pnl']:+.2%} mdd={b['max_drawdown']:.2%} "
              f"sharpe={b['sharpe']:+.2f}", flush=True)


if __name__ == "__main__":
    main()
