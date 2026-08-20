#!/usr/bin/env python
"""Martin каждого selected-фактора на окне допуска (SELECT, val 2023-2024).

Нужен отчёту holdout26_b1: пер-эксповая фигура в стиле fig_growth_compare_*
подсвечивает топ-5 одиночных факторов, и ранжирует их тот же критерий, что в
scripts/plot_growth_selected.py — Martin книги top-10/drop-1 на SELECT-окне
ОСНОВНОЙ панели (data/panel, холдаут не участвует). Для окна холдаута этот
выбор подсветки out-of-sample.

Методика на фактор: сырой вайд (без знака), панель train_val основного каталога,
книга simulate_topk_dropout k=10 n_drop=1 fee=3bp, sim_start=VAL_START,
срез по VAL_END — в точности sim_wide(SPANS["select"]) из scripts/plot_tk_mix.py.

Выход: experiments/holdout26_b1/exp_<N>/factor_select_martin.csv
(fid, martin, net_pnl, sharpe на SELECT).

Окружение прогона восстанавливается из run_meta.json жёстко, панель принудительно
основная, по одному эксперименту на процесс:

    PYTHONPATH=src .venv/bin/python scripts/holdout26_b1_select_martin.py --exp 22
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN_PANEL_DIR = ROOT / "data" / "panel"
OUT_ROOT = ROOT / "experiments" / "holdout26_b1"
TK = dict(k=10, n_drop=1, fee=3e-4)
# прогрев книги перед SELECT-окном. Обязан покрывать гейт вселенной
# MIN_HISTORY_BARS=250 (universe.py: listed.cumsum() внутри переданной панели,
# срез обнуляет счётчик). Прежний 2022-01-01 давал к VAL_START ~235 баров
# (2022 год с 18 нерабочими сессиями), вселенная пустела на первые недели
# SELECT-окна. 2021-01-01 даёт ~480 баров с запасом.
SIM_WARMUP_START = "2021-01-01"


def _bootstrap_env(exp: int) -> dict:
    meta = json.loads((ROOT / "experiments" / f"exp_{exp}" / "run_meta.json").read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ[key] = str(val)
    if meta.get("fitness_book"):
        os.environ["ALPHA_FITNESS_BOOK"] = str(meta["fitness_book"])
    contract = meta.get("contract_dir")
    if contract and Path(contract).is_dir():
        os.environ["ALPHA_HELPER_DIR"] = contract
    os.environ["ALPHA_PANEL_DIR"] = str(MAIN_PANEL_DIR)
    os.environ["ALPHA_PARTITION"] = "train_val"
    return meta


def _load_selected(exp: int) -> dict[str, str]:
    base = ROOT / "experiments" / f"exp_{exp}" / "selected"
    return {d.name: (d / "factor.py").read_text()
            for d in sorted(base.iterdir())
            if d.is_dir() and (d / "factor.py").exists()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, required=True)
    args = ap.parse_args()

    _bootstrap_env(args.exp)
    sys.path.insert(0, str(ROOT / "src"))
    helper_dir = os.environ.get("ALPHA_HELPER_DIR")
    if helper_dir:
        sys.path.insert(0, helper_dir)

    import pandas as pd
    from foundation.panel_loader import load_panel
    from foundation.splits import VAL_START, VAL_END
    from factor_portfolio.topk_sim import simulate_topk_dropout

    selected = _load_selected(args.exp)
    print(f"exp_{args.exp}: {len(selected)} selected-факторов, "
          f"панель {os.environ['ALPHA_PANEL_DIR']}, "
          f"SELECT {pd.Timestamp(VAL_START).date()}..{pd.Timestamp(VAL_END).date()}",
          flush=True)

    panel = load_panel("train_val")
    cut = panel.index.get_level_values("begin") <= pd.Timestamp(VAL_END)
    panel = panel[cut]
    warm = panel.index.get_level_values("begin") >= pd.Timestamp(SIM_WARMUP_START)
    panel_short = panel[warm]

    def _factor_wide(code: str) -> pd.DataFrame:
        ns: dict = {}
        exec(compile(code, "<factor>", "exec"), ns)
        F = ns["entrypoint"](panel)
        F = F.unstack("secid") if isinstance(F, pd.Series) else F
        return F.astype(float)

    rows = []
    n = len(selected)
    for i, (fid, code) in enumerate(selected.items(), 1):
        F = _factor_wide(code)
        sim = simulate_topk_dropout(F[F.index >= pd.Timestamp(SIM_WARMUP_START)],
                                    panel_short, sim_start=str(pd.Timestamp(VAL_START).date()),
                                    **TK)
        rows.append({"fid": fid, "martin": float(sim["martin"]),
                     "net_pnl": float(sim["net_pnl"]), "sharpe": float(sim["sharpe"])})
        if i % 25 == 0 or i == n:
            print(f"  select-Martin: {i}/{n}", flush=True)

    out_dir = OUT_ROOT / f"exp_{args.exp}"
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows).sort_values("martin", ascending=False)
    df.to_csv(out_dir / "factor_select_martin.csv", index=False)
    print(df.head(5).to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
