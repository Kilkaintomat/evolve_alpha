"""Rank alpha_448 seeds on the FIT partition and pick the top-N features.

Ranking metric: |rank_icir| from ic_report against the beta-residual target
(the fitness contour's convention, EVAL_PROTOCOL shift inside). Computed on
FIT bars only (SIM_START..TRAIN_END); the 2-bar target tail past TRAIN_END is
lost to the trim, never read from VAL. Validity comes from the offline seed
validator (validation_report.json) plus a coverage floor on our matrices.

Diagnostic column ts_ic: mean per-stock time-series Spearman between the
factor and its own forward return — cross-sectional skill (rank_icir) does not
imply time-series skill, the report shows both.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from factor_research.ic_metrics import ic_report
from foundation.eval_protocol import EVAL_PROTOCOL
from foundation.market_series import ic_target
from foundation.splits import SIM_START, TRAIN_END
from foundation.universe import liquid_mask

ROOT = Path(__file__).resolve().parents[2]
VALIDATION_REPORT = ROOT / "experiments" / "seed_pools" / "validation_report.json"


def load_validity(report_path: Path = VALIDATION_REPORT) -> dict[str, str]:
    """seed stem -> verdict ('valid' / 'high-NaN' / ...)."""
    data = json.loads(report_path.read_text())
    verdicts: dict[str, str] = {}
    for pool in data["pools"].values():
        for rec in pool.get("formulas", []):
            verdicts[rec["name"]] = rec["verdict"]
    return verdicts


def _ts_ic(F_fit: pd.DataFrame, target_fit: pd.DataFrame, *, min_bars: int = 250) -> float:
    """Mean per-stock time-series Spearman IC at the protocol lag."""
    shifted = target_fit.shift(-EVAL_PROTOCOL.exec_lag_bars)
    vals = []
    for col in F_fit.columns:
        f, t = F_fit[col], shifted[col]
        ok = f.notna() & t.notna()
        if int(ok.sum()) < min_bars:
            continue
        vals.append(float(f[ok].corr(t[ok], method="spearman")))
    return float(np.nanmean(vals)) if vals else float("nan")


def rank_seeds_fit(feature_dir: Path, panel: pd.DataFrame, *,
                   coverage_min: float = 0.5) -> pd.DataFrame:
    """Metric table per cached seed, FIT partition only."""
    ret = panel["ret"].unstack("secid")
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    fit_dates = ret.index[(ret.index >= SIM_START) & (ret.index <= TRAIN_END)]
    target_fit = target.loc[fit_dates]
    mask_fit = liquid_mask(panel).loc[fit_dates]
    verdicts = load_validity()

    rows = []
    for pq in sorted(feature_dir.glob("seed_*.parquet")):
        stem = pq.stem
        F = pd.read_parquet(pq).astype(float)
        F_fit = F.reindex(index=fit_dates, columns=ret.columns)
        cov = (F_fit.notna() & mask_fit).sum(axis=1) / mask_fit.sum(axis=1).replace(0, np.nan)
        coverage = float(cov.dropna().mean() or 0.0)
        rec = {"seed": stem, "coverage": coverage,
               "verdict": verdicts.get(stem, "missing")}
        try:
            rep = ic_report(F_fit, target_fit)
            rec.update({k: float(rep[k]) for k in
                        ("rank_ic", "rank_icir", "ic", "icir", "ic_tstat")})
            rec["ts_ic"] = _ts_ic(F_fit, target_fit)
        except Exception as exc:  # noqa: BLE001
            rec.update({"rank_ic": np.nan, "rank_icir": np.nan, "ic": np.nan,
                        "icir": np.nan, "ic_tstat": np.nan, "ts_ic": np.nan,
                        "verdict": f"ic_error: {type(exc).__name__}"})
        rows.append(rec)
    df = pd.DataFrame(rows).set_index("seed")
    df["abs_rank_icir"] = df["rank_icir"].abs()
    return df.sort_values("abs_rank_icir", ascending=False)


def select_top(ranks: pd.DataFrame, *, k: int = 100,
               coverage_min: float = 0.5) -> list[str]:
    ok = ranks[(ranks["verdict"] == "valid")
               & (ranks["coverage"] >= coverage_min)
               & ranks["abs_rank_icir"].notna()]
    return ok.sort_values("abs_rank_icir", ascending=False).head(k).index.tolist()


def run_ranking(feature_dir: Path, panel: pd.DataFrame, out_dir: Path, *,
                k: int = 100, coverage_min: float = 0.5) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    ranks = rank_seeds_fit(feature_dir, panel, coverage_min=coverage_min)
    ranks.to_csv(out_dir / "seed_ranks.csv")
    top = select_top(ranks, k=k, coverage_min=coverage_min)
    (out_dir / "top100.json").write_text(json.dumps({
        "criterion": "abs(rank_icir) on FIT 2014..2022, beta-residual target",
        "validity": "validation_report verdict == valid, coverage >= %.2f" % coverage_min,
        "k": k, "seeds": top}, indent=1))
    return top
