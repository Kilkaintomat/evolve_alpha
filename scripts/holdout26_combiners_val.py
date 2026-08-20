#!/usr/bin/env python
"""Гонка комбайнеров на VAL при лучшем top-k/drop-n из свипов holdout26.

Вопрос заказчика (2026-08-07): комбайнер в свипах был не выбран, а
преднастроен (П-21 equal_rank). Здесь армы сравниваются честно: обучаемые
фитятся ТОЛЬКО на TRAIN (<= 2022-12-31, recency halflife 252, код стадии 3),
карты обеих книг считаются на VAL 2023-2024. Лучшая пара (k, n_drop) берётся
по val net_pnl из sweep_fit/<set>/metrics.json СВОЕЙ книги; отбор комбайнера
целиком по val, TEST не трогается.

Армы: методы комбайнера из docs/ml_methods_onepage.pdf: equal_rank_fit
(П-21 со знаками FIT, без обучения), ic_blend, ridge, elasticnet, logreg, lightgbm, xgboost,
lambdarank и рекуррентные lstm/gru/alstm (NNCombiner, вход 20 баров).
equal_rank_fit берёт композит fit-свипа файлом и служит якорем паритета:
его карта на лучшем (k,n) обязана совпасть с ячейкой sweep_fit. Арм
equal_rank со знаками VAL удалён 2026-08-07: знаки с окна оценки это
look-ahead.

Сеты: --exp N (selected-факторы) или --set a158|a448 (пул; вайды из
experiments/holdout26_pools/features, знаки из signs.json).

Выход: experiments/holdout26_combiners/<set>/
  <arm>__val.json           карты B1 и B2 (+ поле fit)
  daily_<arm>_<book>.csv    дневные ряды книг
  wides-кэш экспериментов: experiments/holdout26_combiners/wides/<set>/

Запуск (долгий из-за вайдов экспериментов, только tmux):
    PYTHONPATH=src .venv/bin/python scripts/holdout26_combiners_val.py --exp 22
    PYTHONPATH=src .venv/bin/python scripts/holdout26_combiners_val.py --set a448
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
POOLS_DIR = ROOT / "experiments" / "holdout26_pools"
OUT_ROOT = ROOT / "experiments" / "holdout26_combiners"
SIM_STOP = "2026-07-31"
# решение заказчика 2026-08-07: арм equal_rank со знаками VAL удалён из гонки
# (знаки с окна оценки это look-ahead); остался equal_rank_fit со знаками FIT
ML_ARMS = ["equal_rank_fit", "ic_blend", "ridge", "elasticnet",
           "lightgbm", "xgboost", "logreg", "lambdarank"]
# решение заказчика 2026-08-07: из рекуррентных в гонке только alstm
# (lstm/gru исключены; один фит ~38 мин, вклад дублирует alstm)
NN_ARMS = ["alstm"]
ARM_PARAMS: dict[str, dict] = {
    "ridge": {"alpha": 1.0},
    "elasticnet": {"alpha": 1e-3, "l1_ratio": 0.5},
    "lightgbm": {"num_leaves": 7, "learning_rate": 0.05, "n_estimators": 100},
    "lambdarank": {"num_leaves": 15, "learning_rate": 0.05, "n_estimators": 100},
    "xgboost": {}, "logreg": {},
}


def _bootstrap_env(exp: int | None) -> dict:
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, default=None)
    ap.add_argument("--set", dest="pool", choices=("a158", "a448"), default=None)
    ap.add_argument("--arms", default="all",
                    help="all | ml | nn | перечень рук через запятую")
    args = ap.parse_args()
    if (args.exp is None) == (args.pool is None):
        ap.error("нужен ровно один из --exp / --set")
    if args.arms == "all":
        arms = ML_ARMS + NN_ARMS
    elif args.arms == "ml":
        arms = list(ML_ARMS)
    elif args.arms == "nn":
        arms = list(NN_ARMS)
    else:
        arms = [a.strip() for a in args.arms.split(",") if a.strip()]

    meta = _bootstrap_env(args.exp)
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "scripts"))
    helper_dir = os.environ.get("ALPHA_HELPER_DIR")
    if helper_dir:
        sys.path.insert(0, helper_dir)

    import numpy as np
    import pandas as pd
    import run_stage3 as s3
    from foundation.panel_loader import load_panel
    from foundation.splits import SIM_START, TRAIN_END, GATE_START, GATE_END
    from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
    from foundation.market_series import ic_target
    from factor_research.ic_metrics import icir, ic_series
    from factor_portfolio.topk_sim import simulate_topk_dropout
    from factor_portfolio.beta_neutral import simulate_beta_neutral

    set_name = f"exp_{args.exp}" if args.exp is not None else f"pool_{args.pool}"
    out_dir = OUT_ROOT / set_name
    out_dir.mkdir(parents=True, exist_ok=True)

    panel = load_panel("train_val_test")
    panel = panel[panel.index.get_level_values("begin") <= pd.Timestamp(SIM_STOP)]
    begin_lv = panel.index.get_level_values("begin")
    panel_val = panel[begin_lv <= pd.Timestamp(GATE_END)]

    # лучшая пара (k, n_drop) СВОЕЙ книги по val net_pnl из fit-свипов
    # (sweep_fit: знаки FIT 2014-2022, val-знаковый контур исключён как look-ahead)
    best: dict[str, tuple[int, int]] = {}
    for book in ("b1", "b2"):
        m = json.loads((ROOT / "experiments" / f"holdout26_{book}" / "sweep_fit" /
                        set_name / "metrics.json").read_text())
        combos = m["windows"]["val"]["combos"]
        tag = max(combos, key=lambda t: combos[t]["net_pnl"])
        k, nd = tag[1:].split("n")
        best[book] = (int(k), int(nd))
        print(f"{set_name} {book}: лучший на val {tag} "
              f"(pnl={combos[tag]['net_pnl']:+.1%})", flush=True)

    # --- вайды факторов на полной холдаут-панели -----------------------------
    t0 = time.time()
    wides: dict[str, pd.DataFrame] = {}
    signs: dict[str, float] = {}
    if args.pool is not None:
        from ts_alpha.features import seed_files
        pool_dir = "alpha_158" if args.pool == "a158" else "alpha_448"
        names = ({p.stem for p in seed_files("alpha158")} if args.pool == "a158"
                 else {p.stem for p in seed_files("alpha_448")})
        srec = json.loads((POOLS_DIR / "signs.json").read_text())["seeds"]
        for stem in sorted(names):
            f = POOLS_DIR / "features" / f"{stem}.parquet"
            if not f.exists():
                continue
            w = pd.read_parquet(f).astype(float)
            w.index = pd.DatetimeIndex(w.index)
            wides[stem] = w
            signs[stem] = float(srec[stem]["sign"])
    else:
        base = ROOT / "experiments" / f"exp_{args.exp}" / "selected"
        cache = OUT_ROOT / "wides" / set_name
        cache.mkdir(parents=True, exist_ok=True)
        recs = {}
        for d in sorted(base.iterdir()):
            if d.is_dir() and (d / "factor.py").exists():
                recs[d.name] = d
        for i, (fid, d) in enumerate(recs.items(), 1):
            p = cache / f"{fid}.parquet"
            if p.is_file():
                w = pd.read_parquet(p)
                w.index = pd.DatetimeIndex(w.index)
            else:
                w = s3._factor_wide((d / "factor.py").read_text(), panel)
                w.to_parquet(p)
            wides[fid] = w
            signs[fid] = _sign(json.loads((d / "metrics.json").read_text()))
            if i % 50 == 0 or i == len(recs):
                print(f"  вайды: {i}/{len(recs)}", flush=True)
    # отдельные факторы возвращают wide без имён уровней; без нормализации
    # stack/unstack ладдера падает с KeyError 'Level secid not found'
    for w in wides.values():
        w.index.name = "begin"
        w.columns.name = "secid"
    print(f"вайдов: {len(wides)} за {time.time() - t0:.0f}с", flush=True)

    # --- обучающая матрица TRAIN (код series_combiners / stage3) -------------
    t0 = time.time()
    ret = panel["ret"].unstack("secid")
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    fwd = target.shift(-skip)
    wides_fit = {fid: w.loc[:TRAIN_END] for fid, w in wides.items()}
    X_tr = pd.DataFrame({fid: w.stack(future_stack=True)
                         for fid, w in wides_fit.items()})
    y_tr = fwd.stack(future_stack=True).reindex(X_tr.index)
    keep = y_tr.notna()
    xy = (X_tr[keep], y_tr[keep])
    print(f"train xy: {xy[0].shape} за {time.time() - t0:.0f}с", flush=True)

    # вайды окна оценки: короткий хвост перед GATE_START нужен ради shift(1)
    ev_start = pd.Timestamp(GATE_START) - pd.Timedelta(days=45)
    wides_ev = {fid: w.loc[ev_start:GATE_END] for fid, w in wides.items()}

    def _equal_rank(ws: dict[str, pd.DataFrame],
                    sgn: dict[str, float]) -> pd.DataFrame:
        # формула свипов: add с fill_value=0 (пропуск фактора = нулевой вклад)
        n = max(len(ws), 1)
        out = None
        for fid, F in ws.items():
            r = F.rank(axis=1, pct=True)
            term = (r.sub(r.mean(axis=1), axis=0)) * (sgn[fid] / n)
            out = term if out is None else out.add(term, fill_value=0.0)
        return out

    def _signs_fit() -> dict[str, float]:
        """Знаки sign(rank_icir) на FIT-окне SIM_START..TRAIN_END (код stage2)."""
        cache_p = out_dir / "signs_fit.json"
        if cache_p.is_file():
            return {k: float(v) for k, v in
                    json.loads(cache_p.read_text()).items()}
        fit_dates = trim_window_tail(
            ret.index[(ret.index >= SIM_START) & (ret.index <= TRAIN_END)])
        resid_fit = target.loc[fit_dates]
        fwd_fit = resid_fit.shift(-skip)
        out = {}
        for i, (fid, w) in enumerate(wides.items(), 1):
            F_fit = w.reindex(index=fit_dates, columns=fwd_fit.columns)
            v = float(icir(F_fit, fwd_fit, method="spearman"))
            if v != v:
                v = float(ic_series(F_fit, fwd_fit, method="spearman").mean())
            out[fid] = 1.0 if (v != v or v >= 0) else -1.0
            if i % 100 == 0 or i == len(wides):
                print(f"  знаки FIT: {i}/{len(wides)}", flush=True)
        cache_p.write_text(json.dumps(out, ensure_ascii=False, indent=0))
        return out

    def card_b1(comp: pd.DataFrame, tag: str) -> dict:
        k, nd = best["b1"]
        sim = simulate_topk_dropout(comp, panel_val, sim_start=GATE_START,
                                    k=k, n_drop=nd, fee=3e-4)
        pd.DataFrame({"net": sim["net"], "equity": sim["equity"]}).to_csv(
            out_dir / f"daily_{tag}_b1.csv")
        return {kk: float(v) for kk, v in sim.items()
                if isinstance(v, (int, float, np.floating))}

    def card_b2(comp: pd.DataFrame, tag: str) -> dict:
        k, nd = best["b2"]
        res = simulate_beta_neutral(comp, panel, sim_start=GATE_START,
                                    sim_stop=GATE_END, top_k=k, n_drop=nd)
        path = (1.0 + res.net).cumprod()
        pd.DataFrame({"net": res.net, "equity": path}).to_csv(
            out_dir / f"daily_{tag}_b2.csv")
        m = {"net_pnl": float(path.iloc[-1] - 1.0)}
        m.update({kk: float(v) for kk, v in res.metrics.items()
                  if isinstance(v, (int, float, np.floating))})
        return m

    for arm in arms:
        res_path = out_dir / f"{arm}__val.json"
        if res_path.is_file():
            print(f"{arm}: уже посчитан, пропуск", flush=True)
            continue
        t0 = time.time()
        try:
            if arm == "equal_rank_fit":
                # ровно тот же файл, что торгует sweep_fit: паритет без
                # артефактов порядка суммирования (сумма/n против sign/n)
                if args.pool is not None:
                    comp_p = POOLS_DIR / f"composite_p21fit_{args.pool}.parquet"
                else:
                    comp_p = (ROOT / "experiments" / "holdout26_b1" / "sweep_fit"
                              / set_name / "composite_p21fit.parquet")
                if comp_p.is_file():
                    comp = pd.read_parquet(comp_p)
                    comp.index = pd.to_datetime(comp.index)
                    comp = comp.loc[ev_start:GATE_END]
                else:
                    comp = _equal_rank(wides_ev, _signs_fit())
                fit_note = ("без обучения (равные ранги, знаки sign(rank_icir) "
                            "с FIT 2014-2022)")
            elif arm in NN_ARMS:
                from factor_portfolio.nn_combiner import NNCombiner
                nn = NNCombiner(arm).fit(wides_fit, fwd.loc[:TRAIN_END],
                                         seed=0,
                                         recency_halflife=s3.RECENCY_HALFLIFE)
                comp = nn.predict_wide(wides_ev)
                fit_note = (f"NN fit на TRAIN, lookback {nn.lookback}, "
                            f"hidden {nn.hidden}")
            else:
                cmb = s3._fit_ladder(arm, {}, params=ARM_PARAMS.get(arm), xy=xy)
                comp = s3._composite_on_panel("ladder", panel_val, {}, signs,
                                              cmb, wides=wides_ev)
                fit_note = (f"ладдер {arm} на TRAIN, recency {s3.RECENCY_HALFLIFE}"
                            + (f", фолбэк в {cmb.mode}" if cmb.mode != arm else ""))
            row = {"set": set_name, "arm": arm, "partition": "val",
                   "fit": fit_note,
                   "best_kn": {b: {"k": best[b][0], "n_drop": best[b][1]}
                               for b in best},
                   "b1": card_b1(comp, arm), "b2": card_b2(comp, arm),
                   "seconds": round(time.time() - t0, 1)}
            res_path.write_text(json.dumps(row, indent=2, ensure_ascii=False,
                                           default=float))
            print(f"{arm}: b1 pnl={row['b1']['net_pnl']:+.1%} "
                  f"sharpe={row['b1']['sharpe']:+.2f} | "
                  f"b2 pnl={row['b2']['net_pnl']:+.1%} "
                  f"sharpe={row['b2']['sharpe']:+.2f} ({row['seconds']:.0f}с)",
                  flush=True)
        except Exception as exc:  # noqa: BLE001 - одна рука не роняет остальные
            print(f"{arm}: FAILED {type(exc).__name__}: {exc}", flush=True)

    # паритет якоря: equal_rank_fit на лучшем (k,n) против ячейки fit-свипа
    er = json.loads((out_dir / "equal_rank_fit__val.json").read_text())
    for book in ("b1", "b2"):
        m = json.loads((ROOT / "experiments" / f"holdout26_{book}" / "sweep_fit" /
                        set_name / "metrics.json").read_text())
        k, nd = best[book]
        ref = m["windows"]["val"]["combos"][f"k{k}n{nd}"]["net_pnl"]
        got = er[book]["net_pnl"]
        ok = abs(ref - got) < 1e-9
        print(f"паритет equal_rank_fit {book} k{k}n{nd}: sweep={ref:+.4%} "
              f"got={got:+.4%} {'OK' if ok else 'РАСХОЖДЕНИЕ'}", flush=True)


if __name__ == "__main__":
    main()
