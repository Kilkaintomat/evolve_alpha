"""Pre-flight for the exp_11 "ricir" fitness: does it transfer where Calmar did not?

For every unique exp_9 stage-2 factor, recompute on the TRAIN (fitness) panel:
  * recency-weighted annualized RankICIR (half-life 252) — the new fitness core,
  * annual gross turnover of the tail-signal book (tail 0.2 and 1.0) — the penalty input,
then join the V1/V2 outcomes from stage2_report.json + diagnostics/transfer.json and
measure the Spearman transfer of the NEW fitness (with a lambda sweep) against:
  * v1_rank_icir_val (2020-2022 signal quality),
  * v1_calmar_val (2020-2022 book quality),
  * rank_ic_v2 (2023).

Go/no-go: if the recency fitness shows rho ~0 like Calmar did, launching exp_11 on the
same 2014-2019 span is pointless and the partition itself must move.

Usage: env PYTHONPATH=src .venv/bin/python scripts/calibrate_fitness_exp9.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))
sys.path.insert(0, str(ROOT / "scripts"))

from scipy import stats as sps  # noqa: E402

from foundation.panel_loader import load_panel  # noqa: E402
from foundation.market_series import market_return, market_clean_enabled  # noqa: E402
from foundation.eval_protocol import EVAL_PROTOCOL  # noqa: E402
from factor_research.ic_metrics import residualize_returns, ic_series  # noqa: E402
from alpha_factors.validate import _recency_icir, _signal_weights_wide  # noqa: E402
import run_stage3 as s3  # noqa: E402

EXP = 9
LAMBDAS = (0.0, 0.0025, 0.005, 0.01, 0.02)
OUT = ROOT / "experiments" / f"exp_{EXP}" / "diagnostics" / "fitness_calibration.json"


def _rho(df: pd.DataFrame, x: str, y: str) -> tuple[float, int]:
    sub = df[[x, y]].dropna()
    if len(sub) < 10:
        return float("nan"), len(sub)
    return float(sps.spearmanr(sub[x], sub[y])[0]), len(sub)


def main() -> None:
    facs, _meta, stage2 = s3._load_factors(EXP)
    s2f = stage2["factors"]
    tj = json.loads((ROOT / "experiments" / f"exp_{EXP}" / "diagnostics" /
                     "transfer.json").read_text())
    v2 = {r["keeper"]: r for r in tj["per_factor"]}

    panel = load_panel("train", include_warmup=True)
    ret = panel["ret"].unstack("secid")
    target = residualize_returns(ret, market_return(panel),
                                 window_bars=EVAL_PROTOCOL.beta_window_bars) \
        if market_clean_enabled() else ret
    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    fwd = target.shift(-skip)
    listed = ret.notna()

    rows, errors = [], []
    for i, kid in enumerate(s2f):
        if kid not in facs:
            continue
        try:
            F = s3._factor_wide(facs[kid]["code"], panel).reindex(columns=ret.columns)
            ics = ic_series(F, fwd, method="spearman")
            turn02 = float(_signal_weights_wide(F, listed, 0.2)
                           .diff().abs().sum(axis=1).iloc[1:].mean() * 252)
            turn10 = float(_signal_weights_wide(F, listed, 1.0)
                           .diff().abs().sum(axis=1).iloc[1:].mean() * 252)
            m = facs[kid]["metrics"]
            rows.append({
                "id": kid,
                "ricir_rec": float(_recency_icir(ics, 252.0)),
                "ricir_plain_ann": float(ics.mean() / ics.std() * np.sqrt(252))
                if ics.std() > 1e-12 else np.nan,
                "turn_ann_tail02": turn02, "turn_ann_tail10": turn10,
                "fit_calmar": m.get("calmar"), "fit_fitness": m.get("fitness"),
                "v1_rank_icir": s2f[kid].get("rank_icir_val"),
                "v1_rank_ic": s2f[kid].get("rank_ic_val"),
                "v1_calmar": s2f[kid].get("calmar_val"),
                "v2_rank_ic": v2.get(kid, {}).get("rank_ic_v2"),
                "v2_rank_icir": v2.get(kid, {}).get("rank_icir_v2"),
            })
        except Exception as exc:  # noqa: BLE001
            errors.append({"id": kid, "error": repr(exc)[:120]})
        if (i + 1) % 25 == 0:
            print(f"  {i + 1}/{len(s2f)} evaluated")
    df = pd.DataFrame(rows)
    print(f"evaluated {len(df)} factors, {len(errors)} errors")

    out: dict = {"n": int(len(df)), "errors": errors, "transfer": {}, "lambda_sweep": {}}
    for x in ("ricir_rec", "ricir_plain_ann", "fit_calmar"):
        for y in ("v1_rank_icir", "v1_rank_ic", "v1_calmar", "v2_rank_ic"):
            rho, n = _rho(df, x, y)
            out["transfer"][f"{x}->{y}"] = {"spearman": rho, "n": n}
            print(f"  {x:16s} -> {y:14s} rho={rho:+.3f} (n={n})")

    print("\nlambda sweep (fitness = ricir_rec - lambda * turn_ann_tail02):")
    for lam in LAMBDAS:
        df["fit_new"] = df["ricir_rec"] - lam * df["turn_ann_tail02"]
        rec = {}
        for y in ("v1_rank_icir", "v1_calmar", "v2_rank_ic"):
            rec[y] = _rho(df, "fit_new", y)[0]
        top = df.nlargest(16, "fit_new")
        rec["top_decile_turnover"] = float(top["turn_ann_tail02"].mean())
        rec["top_decile_v1_rank_icir"] = float(top["v1_rank_icir"].mean())
        out["lambda_sweep"][str(lam)] = rec
        print(f"  lambda={lam:<7} rho_v1_icir={rec['v1_rank_icir']:+.3f} "
              f"rho_v1_calmar={rec['v1_calmar']:+.3f} rho_v2_ic={rec['v2_rank_ic']:+.3f} "
              f"top16 turn={rec['top_decile_turnover']:.0f}x "
              f"top16 v1_icir={rec['top_decile_v1_rank_icir']:.3f}")

    out["turnover_distribution_tail02"] = {
        k: float(v) for k, v in
        df["turn_ann_tail02"].describe(percentiles=[0.1, 0.5, 0.9]).items()}
    out["ricir_rec_distribution"] = {
        k: float(v) for k, v in
        df["ricir_rec"].describe(percentiles=[0.1, 0.5, 0.9]).items()}
    out["per_factor"] = json.loads(df.to_json(orient="records"))
    OUT.write_text(json.dumps(out, indent=2, default=float))
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
