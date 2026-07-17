#!/usr/bin/env python3
"""Calibrate lambda for the exp_16 fitness net_pnl - lambda*UlcerIndex.

User decision 2026-07-17: the drawdown penalty is LIGHT, pnl dominates -- take
lambda so the MEDIAN penalty contribution is ~25% of the median pnl contribution
across the 158 Alpha158 pool seeds run through the phase-5 top-10/drop-1 book on
the fitness partition (train, warmup included, sim from SIM_START).

Writes experiments/exp_tk/lambda_calibration.json and prints the summary.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
SNAP = REPO / "src" / "alpha_factors_tk_martin"  # seeds + helper + embedded ops
sys.path.insert(0, str(SNAP))

from foundation.panel_loader import load_panel  # noqa: E402
from foundation.splits import SIM_START  # noqa: E402
from factor_portfolio.topk_sim import simulate_topk_dropout  # noqa: E402

PENALTY_SHARE = 0.25


def main() -> None:
    panel = load_panel("train", include_warmup=True)
    seeds = sorted((SNAP / "initial_programs").glob("seed_a158_*.py"))
    rows = []
    for i, f in enumerate(seeds, 1):
        spec = importlib.util.spec_from_file_location(f.stem, f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        factor = mod.entrypoint(panel)
        r = simulate_topk_dropout(factor, panel, sim_start=SIM_START)
        rows.append({"seed": f.stem, "net_pnl": r["net_pnl"], "ulcer": r["ulcer"],
                     "martin": r["martin"], "cagr": r["cagr"]})
        if i % 40 == 0:
            print(f"{i}/{len(seeds)}...", flush=True)

    pnl = np.array([x["net_pnl"] for x in rows])
    ui = np.array([x["ulcer"] for x in rows])
    med_pnl, med_ui = float(np.median(pnl)), float(np.median(ui))
    lam_raw = PENALTY_SHARE * med_pnl / max(med_ui, 1e-9)
    lam = float(np.round(lam_raw, 1))
    shares = lam * ui / np.where(np.abs(pnl) > 1e-9, np.abs(pnl), np.nan)

    out = {
        "n_seeds": len(rows),
        "median_net_pnl": med_pnl,
        "median_ulcer": med_ui,
        "penalty_share_target": PENALTY_SHARE,
        "lambda_raw": lam_raw,
        "lambda": lam,
        "median_penalty_share_at_lambda": float(np.nanmedian(shares)),
        "pnl_quartiles": [float(q) for q in np.percentile(pnl, [25, 50, 75])],
        "ulcer_quartiles": [float(q) for q in np.percentile(ui, [25, 50, 75])],
        "martin_quartiles": [float(q) for q in np.percentile(
            [x["martin"] for x in rows], [25, 50, 75])],
        "seeds": rows,
    }
    dst = REPO / "experiments" / "exp_tk"
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "lambda_calibration.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "seeds"}, indent=1))


if __name__ == "__main__":
    main()
