#!/usr/bin/env python
"""Комбайнеры на библиотеке одного прогона серии Э-3: фит на TRAIN, карты на выборке.

Руки: equal_rank (базовая, П-21), ic_blend (веса ICIR по TRAIN), ridge, elasticnet,
lightgbm, xgboost, logreg (5 ML), lambdarank (справочная), lstm / gru / alstm
(NN-комбайнер, регрессия на форвардный резидуальный ретёрн). Все обучаемые руки
фитятся ТОЛЬКО на TRAIN (recency halflife 252, как ладдер стадии 3), карты
считаются на выборке --partition с перезапуском книги: B1 (close) и B2.

Запускать по одному эксперименту на процесс (окружение прогона из run_meta):

    PYTHONPATH=src .venv/bin/python scripts/series_combiners.py --exp 21 \
        --partition val --arms ml        # ml | nn | all | список рук

Выход: experiments/comparison_e3/combiners/exp_<N>/<arm>__<part>.json + daily csv.
Вайды факторов кэшируются в experiments/comparison_e3/wides_cache/.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ML_ARMS = ["equal_rank", "ic_blend", "ridge", "elasticnet", "lightgbm",
           "xgboost", "logreg", "lambdarank"]
NN_ARMS = ["lstm", "gru", "alstm"]
ARM_PARAMS: dict[str, dict] = {
    "ridge": {"alpha": 1.0},
    # alpha порядка таргета (дневной резидуальный ретёрн ~1e-2): alpha 0.5 из сетки
    # стадии 3 зануляет все коэффициенты и рука вырождается в кэш
    "elasticnet": {"alpha": 1e-3, "l1_ratio": 0.5},
    "lightgbm": {"num_leaves": 7, "learning_rate": 0.05, "n_estimators": 100},
    "lambdarank": {"num_leaves": 15, "learning_rate": 0.05, "n_estimators": 100},
    "xgboost": {}, "logreg": {},
}


def _bootstrap_env(exp: int, partition: str) -> dict:
    meta = json.loads((ROOT / "experiments" / f"exp_{exp}" / "run_meta.json").read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ.setdefault(key, str(val))
    if meta.get("fitness_book"):
        os.environ.setdefault("ALPHA_FITNESS_BOOK", str(meta["fitness_book"]))
    contract = meta.get("contract_dir")
    if contract and Path(contract).is_dir():
        os.environ.setdefault("ALPHA_HELPER_DIR", contract)
    if partition == "test":
        # физический замок панели: без него load_panel("test") откажет
        os.environ["ALPHA_PARTITION"] = "test"
    return meta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--partition", choices=["val", "test"], default="val")
    ap.add_argument("--arms", default="ml",
                    help="ml | nn | all | перечень рук через запятую")
    ap.add_argument("--out", default="experiments/comparison_e3/combiners")
    ap.add_argument("--cache", default="experiments/comparison_e3/wides_cache")
    args = ap.parse_args()

    meta = _bootstrap_env(args.exp, args.partition)
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "scripts"))

    import numpy as np
    import pandas as pd
    import run_stage3 as s3

    from foundation.panel_loader import load_panel
    from foundation.splits import TRAIN_END, GATE_START, GATE_END, TEST_START
    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.market_series import ic_target
    from foundation.tz_walkforward import FULL_GRID, run_walkforward
    from factor_portfolio.beta_neutral import simulate_beta_neutral

    if args.arms == "ml":
        arms = list(ML_ARMS)
    elif args.arms == "nn":
        arms = list(NN_ARMS)
    elif args.arms == "all":
        arms = ML_ARMS + NN_ARMS
    else:
        arms = [a.strip() for a in args.arms.split(",") if a.strip()]

    exp_dir = s3.EXPERIMENTS / f"exp_{args.exp}"
    champ = json.loads((exp_dir / "champion" / "research_metrics.json").read_text())
    library: list[str] = champ["library"]
    signs = {k: float(v) for k, v in champ["combiner_signs"].items()}
    code_by_id = {fid: (exp_dir / "all_elites" / fid / "strategy.py").read_text()
                  for fid in library}
    out_dir = ROOT / args.out / f"exp_{args.exp}"
    out_dir.mkdir(parents=True, exist_ok=True)

    def cached_wides(panel, panel_tag: str) -> dict[str, "pd.DataFrame"]:
        cdir = ROOT / args.cache / f"exp_{args.exp}" / panel_tag
        cdir.mkdir(parents=True, exist_ok=True)
        wides = {}
        for fid, code in code_by_id.items():
            p = cdir / f"{fid}.parquet"
            if p.is_file():
                w = pd.read_parquet(p)
                w.index = pd.DatetimeIndex(w.index)
            else:
                w = s3._factor_wide(code, panel)
                w.to_parquet(p)
            wides[fid] = w
        return wides

    # --- обучающие данные (TRAIN) --------------------------------------------
    t0 = time.time()
    tv_panel = load_panel("train_val")
    wides_tv = cached_wides(tv_panel, "train_val")
    ret_tv = tv_panel["ret"].unstack("secid")
    target_tv = ic_target(ret_tv, tv_panel,
                          beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    fwd_tv = target_tv.shift(-skip)
    # ладдерная матрица: как s3._train_xy, но на кэшированных вайдах
    X_tr = pd.DataFrame({fid: w.stack(future_stack=True) for fid, w in wides_tv.items()})
    y_tr = fwd_tv.stack(future_stack=True).reindex(X_tr.index)
    on_fit = X_tr.index.get_level_values(0) <= TRAIN_END
    keep = y_tr.notna() & on_fit
    xy = (X_tr[keep], y_tr[keep])
    print(f"train xy: {xy[0].shape} за {time.time() - t0:.0f}с")

    # --- панель оценки -------------------------------------------------------
    if args.partition == "val":
        eval_panel = load_panel("val", include_warmup=True)
        start, stop = GATE_START, GATE_END
    else:
        eval_panel = load_panel("test", include_warmup=True)
        start, stop = TEST_START, None
    wides_ev = cached_wides(eval_panel, args.partition)

    def card_b1(comp, tag: str) -> dict:
        wf = run_walkforward(eval_panel, comp, sim_start=start, sim_stop=stop,
                             grid=FULL_GRID, price_basis="close")
        wf.daily.to_csv(out_dir / f"daily_{tag}[close].csv")
        return {k: float(v) for k, v in wf.metrics.items()}

    def card_b2(comp, tag: str) -> dict:
        b2 = simulate_beta_neutral(comp, eval_panel, sim_start=start, sim_stop=stop)
        path = (1.0 + b2.net).cumprod()
        pd.DataFrame({"net": b2.net, "equity": path}).to_csv(
            out_dir / f"daily_{tag}[B2].csv")
        return {k: float(v) for k, v in b2.metrics.items()}

    for arm in arms:
        res_path = out_dir / f"{arm}__{args.partition}.json"
        if res_path.is_file():
            print(f"{arm}: уже посчитан, пропуск")
            continue
        t0 = time.time()
        try:
            if arm in ("equal_rank",):
                comp = s3._composite_on_panel("equal_rank", eval_panel, code_by_id,
                                              signs, None, wides=wides_ev)
                fit_note = "без обучения (знаки окна допуска)"
            elif arm in NN_ARMS:
                from factor_portfolio.nn_combiner import NNCombiner
                wides_fit = {fid: w.loc[:TRAIN_END] for fid, w in wides_tv.items()}
                nn = NNCombiner(arm).fit(wides_fit, fwd_tv.loc[:TRAIN_END],
                                         seed=0, recency_halflife=s3.RECENCY_HALFLIFE)
                comp = nn.predict_wide(wides_ev)
                fit_note = f"NN fit на TRAIN, lookback {nn.lookback}, hidden {nn.hidden}"
            else:
                cmb = s3._fit_ladder(arm, code_by_id, params=ARM_PARAMS.get(arm),
                                     xy=xy)
                # метка "ladder" уводит _composite_on_panel в ветку cmb.predict:
                # имена ic_blend/equal_rank там перехватываются как без-модельные бленды
                comp = s3._composite_on_panel("ladder", eval_panel, code_by_id, signs,
                                              cmb, wides=wides_ev)
                fit_note = (f"ладдер {arm} на TRAIN, recency {s3.RECENCY_HALFLIFE}"
                            + (f", фолбэк в {cmb.mode}" if cmb.mode != arm else ""))
            row = {"exp": args.exp, "arm": arm, "partition": args.partition,
                   "fitness": meta.get("fitness"), "fitness_book": meta.get("fitness_book"),
                   "fit": fit_note,
                   "b1": card_b1(comp, f"{arm}__{args.partition}"),
                   "b2": card_b2(comp, f"{arm}__{args.partition}"),
                   "seconds": round(time.time() - t0, 1)}
            res_path.write_text(json.dumps(row, indent=2, ensure_ascii=False,
                                           default=float))
            print(f"{arm}: b1 pnl={row['b1']['net_pnl']:+.1%} "
                  f"sharpe={row['b1']['sharpe']:+.2f} mdd={row['b1']['max_drawdown']:.1%} | "
                  f"b2 pnl={row['b2']['net_pnl']:+.1%} sharpe={row['b2']['sharpe']:+.2f} "
                  f"({row['seconds']:.0f}с)")
        except Exception as exc:  # noqa: BLE001 - одна рука не роняет остальные
            print(f"{arm}: FAILED {type(exc).__name__}: {exc}")
    print(f"готово: exp_{args.exp} {args.partition} arms={arms}")


if __name__ == "__main__":
    main()
