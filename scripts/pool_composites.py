#!/usr/bin/env python
"""Композиты П-21 для пулов сидов alpha_448 и alpha158 на холдаут-панели.

Бенчмарки к свипам holdout26_b1/holdout26_b2: те же правила, что у композитов
exp_22/23/24, но факторы берутся не из selected/, а из пула сидов целиком.

Шаги:
1. Wide-матрицы всех 448 сидов src/seed_pools/alpha_448 на полной истории
   холдаут-панели (2013-01-08..2026-07-31), кэш через
   ts_alpha.features.build_feature_cache (float32-parquet на сид, universe-маска).
   alpha158 это подмножество alpha_448 с теми же именами файлов, отдельно
   не считается.
2. Знак каждого сида: sign(rank_icir_val) по коду stage2
   (scripts/run_stage2.py: icir(F_val, fwd_val, method="spearman") на окне
   GATE_START..GATE_END 2023-2024, таргет ic_target), фолбэк sign(rank_ic),
   при отсутствии данных +1. Решение заказчика 2026-08-07: конвенция П-21,
   как у экспериментов.
3. Композиты comp = сумма(центрированный pct-ранг x знак) / n:
   composite_p21_a448.parquet (все ok-сиды) и composite_p21_a158.parquet
   (пересечение с именами src/seed_pools/alpha158). Сиды со статусом error
   в манифесте исключаются и из суммы, и из n.

Выход: experiments/holdout26_pools/
  features/<seed>.parquet, manifest.json   кэш wide-матриц
  signs.json                               icir/rank_ic и знак на сид
  composite_p21_a448.parquet, composite_p21_a158.parquet

Запуск (долгий, только tmux):
    PYTHONPATH=src .venv/bin/python scripts/pool_composites.py [--procs 8]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PANEL_DIR = ROOT / "data" / "panel_holdout_202603_202607"
OUT_ROOT = ROOT / "experiments" / "holdout26_pools"
SIM_STOP = "2026-07-31"

os.environ["ALPHA_PANEL_DIR"] = str(PANEL_DIR)
os.environ["ALPHA_PARTITION"] = "test"
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=8)
    args = ap.parse_args()

    import pandas as pd
    from foundation.panel_loader import load_panel
    from foundation.market_series import ic_target
    from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
    from foundation.splits import GATE_START, GATE_END
    from factor_research.ic_metrics import icir, ic_series
    from ts_alpha.features import build_feature_cache, seed_files

    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    feat_dir = OUT_ROOT / "features"

    panel = load_panel("train_val_test")
    cut = panel.index.get_level_values("begin") <= pd.Timestamp(SIM_STOP)
    panel = panel[cut]
    bars = panel.index.get_level_values("begin").unique().sort_values()
    print(f"панель {bars[0].date()}..{bars[-1].date()}, {len(bars)} баров", flush=True)

    manifest = build_feature_cache(panel, feat_dir, pool="alpha_448",
                                   procs=args.procs)
    n_ok = manifest["n_ok"]
    print(f"кэш факторов: {n_ok}/{manifest['n_files']} ok", flush=True)
    for stem, rec in sorted(manifest["seeds"].items()):
        if rec["status"] != "ok":
            print(f"  ПРОПУЩЕН {stem}: {rec['status']}", flush=True)

    # Таргет и знаки на окне допуска, код stage2 (run_stage2.py, pass 2).
    # Таргет считается на полной панели: прогрев беты (250 баров) внутри неё,
    # значения на VAL совпадают с val-панелью stage2.
    ret_wide = panel["ret"].unstack("secid")
    target = ic_target(ret_wide, panel,
                       beta_window_bars=EVAL_PROTOCOL.beta_window_bars,
                       clean_mode=os.environ.get("ALPHA_MARKET_CLEAN", "resid"))
    val_dates = trim_window_tail(
        ret_wide.index[(ret_wide.index >= GATE_START) & (ret_wide.index <= GATE_END)])
    resid_val = target.loc[val_dates]
    fwd_val = resid_val.shift(-(EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars))
    print(f"окно знаков: {val_dates[0].date()}..{val_dates[-1].date()}, "
          f"{len(val_dates)} баров", flush=True)

    a158_names = {p.stem for p in seed_files("alpha158")}
    ok_stems = [s for s, r in sorted(manifest["seeds"].items()) if r["status"] == "ok"]

    signs: dict[str, dict] = {}
    sum_448 = None
    sum_158 = None
    n_158 = 0
    for i, stem in enumerate(ok_stems, 1):
        F = pd.read_parquet(feat_dir / f"{stem}.parquet").astype(float)
        F_val = F.reindex(index=val_dates, columns=fwd_val.columns)
        icir_val = float(icir(F_val, fwd_val, method="spearman"))
        rank_ic = float(ic_series(F_val, fwd_val, method="spearman").mean())
        if icir_val == icir_val:
            sign = 1.0 if icir_val >= 0 else -1.0
        elif rank_ic == rank_ic:
            sign = 1.0 if rank_ic >= 0 else -1.0
        else:
            sign = 1.0
        signs[stem] = {"rank_icir_val": icir_val, "rank_ic_val": rank_ic,
                       "sign": sign, "in_alpha158": stem in a158_names}
        r = F.rank(axis=1, pct=True)
        term = (r.sub(r.mean(axis=1), axis=0)) * sign
        sum_448 = term if sum_448 is None else sum_448.add(term, fill_value=0.0)
        if stem in a158_names:
            sum_158 = term if sum_158 is None else sum_158.add(term, fill_value=0.0)
            n_158 += 1
        if i % 50 == 0 or i == len(ok_stems):
            print(f"  знаки и ранги: {i}/{len(ok_stems)}", flush=True)

    comp_448 = sum_448 / len(ok_stems)
    comp_158 = sum_158 / n_158
    comp_448.to_parquet(OUT_ROOT / "composite_p21_a448.parquet")
    comp_158.to_parquet(OUT_ROOT / "composite_p21_a158.parquet")

    n_neg = sum(1 for r in signs.values() if r["sign"] < 0)
    payload = {
        "panel_dir": str(PANEL_DIR),
        "sim_stop": SIM_STOP,
        "signs_window": f"{val_dates[0].date()}..{val_dates[-1].date()}",
        "signs_rule": "sign(rank_icir_val), фолбэк sign(rank_ic), иначе +1; "
                      "icir по коду stage2 (spearman, таргет ic_target)",
        "n_a448": len(ok_stems),
        "n_a158": n_158,
        "n_negative_sign": n_neg,
        "seeds": signs,
    }
    (OUT_ROOT / "signs.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1))
    print(f"композиты записаны: a448 n={len(ok_stems)}, a158 n={n_158}, "
          f"отрицательных знаков {n_neg}", flush=True)


if __name__ == "__main__":
    main()
