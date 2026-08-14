#!/usr/bin/env python3
"""A/B/C of ranking losses for the Stage-3 combiner. Descriptive only, never selection.

Pre-registration: docs/ltr_ab_preregistration.md. Read it before changing anything here —
the metric, the decision rule and the status of the result were fixed there BEFORE the
first run, and this script is only their execution.

Arms (equal budget: 100 iterations, lr 0.05):
    equal_rank         anchor, the live pre-registered combiner, no learnable parameters
    lambdarank         LightGBM LambdaRank, relevance forced into 5 grades
    lightgbm           LightGBM regression, secondary anchor ("loss or just boosting?")
    yetirank           CatBoost YetiRank, continuous relevance, stochastic pair sampling
    yetirank_pairwise  CatBoost YetiRankPairwise

Two independent sources of variation, per pre-registration §5.1:
    * model seed 0..9 — training instability; degenerate for the deterministic arms;
    * moving-block bootstrap over gate-window bars — window noise, shared block draw across
      all arms so the difference is PAIRED.

The deferred sample is never touched: the script refuses to run with ALPHA_PARTITION=test.

Usage:
    PYTHONPATH=src .venv/bin/python scripts/ltr_ab_experiment.py --exp 14
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

# run_stage3 owns the protocol: design matrix, target, universe, gate window. Importing its
# helpers instead of re-deriving them is what makes the arms comparable to the live stage by
# construction rather than by careful copying.
from run_stage3 import (  # noqa: E402
    RECENCY_HALFLIFE,
    _factor_wide,
    _load_factors,
    _train_xy,
)
from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail  # noqa: E402
from foundation.market_series import ic_target  # noqa: E402
from foundation.panel_loader import load_panel  # noqa: E402
from foundation.splits import GATE_END, GATE_START  # noqa: E402
from foundation.universe import apply_universe  # noqa: E402
from factor_research.ic_metrics import ic_series  # noqa: E402
from factor_portfolio.combiner import Combiner  # noqa: E402

OUT_DIR = ROOT / "experiments" / "ltr_ab"

# Equal budget across arms; see pre-registration §3 for why depth 4 pairs with num_leaves 15.
BUDGET = {"n_estimators": 100, "learning_rate": 0.05}


class Arm(NamedTuple):
    label: str          # name in the report; unique
    mode: str           # Combiner mode
    params: dict
    stochastic: bool    # False -> a single seed, the arm is a point mass
    feature_norm: str = "zscore"


ARMS: list[Arm] = [
    Arm("equal_rank", "equal_rank", {}, False),
    Arm("lambdarank", "lambdarank", {**BUDGET, "num_leaves": 15}, False),
    Arm("lightgbm", "lightgbm", {**BUDGET, "num_leaves": 15}, True),
    # Control added by pre-registration amendment §5.2: same engine as the YetiRank arms,
    # same objective family as `lightgbm`. Without it a CatBoost-vs-LightGBM gap cannot be
    # attributed to the ranking loss.
    Arm("catboost", "catboost", {**BUDGET, "depth": 4}, True),
    Arm("yetirank", "yetirank", {**BUDGET, "depth": 4}, True),
    Arm("yetirank_pairwise", "yetirank_pairwise", {**BUDGET, "depth": 4}, True),
    # Follow-up §9: same arms on RANK features, the transform equal_rank uses. Separates
    # "the gap to equal_rank is the normalization" from "the gap is learning the weights".
    Arm("yetirank_rankfeat", "yetirank", {**BUDGET, "depth": 4}, True, "rank"),
    Arm("lightgbm_rankfeat", "lightgbm", {**BUDGET, "num_leaves": 15}, True, "rank"),
]
SEEDS = list(range(10))
BLOCK_LEN = 21          # ~ one trading month; daily IC is autocorrelated
N_BOOT = 1000
CI_LEVEL = 90           # percent


def _assert_holdout_closed() -> None:
    """Pre-registration §4: the deferred sample is not part of this experiment."""
    part = os.environ.get("ALPHA_PARTITION", "").strip().lower()
    if part == "test":
        raise SystemExit(
            "ALPHA_PARTITION=test: this experiment must never open the deferred sample. "
            "Unset it and re-run."
        )


def _library(exp_id: int) -> dict[str, str]:
    """Stage-2 admitted factors of the experiment, as {factor_id: source code}."""
    facs, _meta, stage2 = _load_factors(exp_id)
    if not stage2 or not stage2.get("admitted"):
        raise SystemExit(f"exp_{exp_id}: stage2_report.json has no 'admitted' list")
    ids = [fid for fid in stage2["admitted"] if fid in facs]
    missing = set(stage2["admitted"]) - set(ids)
    if missing:
        print(f"  warn: {len(missing)} admitted ids absent from all_elites/, skipped")
    return {fid: facs[fid]["code"] for fid in ids}


def _gate_design(code_by_id: dict[str, str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DatetimeIndex]:
    """Gate-window design matrix, forward residual target and its bars.

    Mirrors run_stage3's gate block: universe-masked factor wides, T+2 forward residual
    return, window tail trimmed so no target leaks into the deferred sample.
    """
    val_panel = load_panel("val", include_warmup=True)
    ret_val = val_panel["ret"].unstack("secid")
    target_val = ic_target(ret_val, val_panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    gate_dates = trim_window_tail(
        ret_val.index[(ret_val.index >= GATE_START) & (ret_val.index <= GATE_END)])
    fwd_gate = target_val.loc[gate_dates].shift(
        -(EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars))

    cols = {}
    for fid, code in code_by_id.items():
        wide = apply_universe(_factor_wide(code, val_panel), val_panel).reindex(gate_dates)
        cols[fid] = wide.stack(future_stack=True)
    X_gate = pd.DataFrame(cols)
    X_gate.index.names = ["begin", "secid"]
    return X_gate, fwd_gate, gate_dates


def _ic_by_bar(composite: pd.Series, fwd_gate: pd.DataFrame,
               gate_dates: pd.DatetimeIndex) -> np.ndarray:
    """Per-bar Spearman IC of a composite against the forward residual return."""
    wide = composite.unstack("secid").reindex(gate_dates)
    ics = ic_series(wide, fwd_gate, method="spearman")
    return ics.reindex(gate_dates).to_numpy(dtype=float)


def _equal_rank_composite(X_gate: pd.DataFrame, signs: dict[str, float]) -> pd.Series:
    """П-21 combiner: equal weight on every factor's cross-sectional rank, sign from the gate."""
    parts = []
    for fid in X_gate.columns:
        wide = X_gate[fid].unstack("secid")
        r = wide.rank(axis=1, pct=True)
        parts.append((r.sub(r.mean(axis=1), axis=0)) * signs.get(fid, 1.0))
    comp = sum(parts) / max(len(parts), 1)
    out = comp.stack(future_stack=True)
    out.index.names = ["begin", "secid"]
    return out.reindex(X_gate.index).rename("composite")


def _block_bootstrap_indices(n_bars: int, rng: np.random.Generator) -> np.ndarray:
    """One moving-block resample of bar positions, length n_bars."""
    n_blocks = int(np.ceil(n_bars / BLOCK_LEN))
    starts = rng.integers(0, max(n_bars - BLOCK_LEN + 1, 1), size=n_blocks)
    idx = np.concatenate([np.arange(s, min(s + BLOCK_LEN, n_bars)) for s in starts])
    return idx[:n_bars]


def _nanmean(a: np.ndarray) -> float:
    return float(np.nanmean(a)) if np.isfinite(a).any() else float("nan")


def _nanmean_rows(rows: list[np.ndarray]) -> np.ndarray:
    """Average IC series across seeds, tolerating bars that are all-NaN in every seed.

    The trimmed tail of the gate window has no forward target, so those bars carry no IC in
    any seed; a bare np.nanmean would emit "Mean of empty slice" for each of them.
    """
    stack = np.vstack(rows)
    out = np.full(stack.shape[1], np.nan)
    ok = np.isfinite(stack).any(axis=0)
    out[ok] = np.nanmean(stack[:, ok], axis=0)
    return out


def _summary(ic: np.ndarray) -> dict[str, float]:
    m = _nanmean(ic)
    sd = float(np.nanstd(ic, ddof=1)) if np.isfinite(ic).sum() > 1 else float("nan")
    return {"rank_ic": m, "ic_std": sd, "icir": (m / sd) if sd and sd > 1e-12 else float("nan")}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exp", type=int, default=14, help="experiment id for the factor library")
    ap.add_argument("--seeds", type=int, default=len(SEEDS), help="number of model seeds")
    ap.add_argument("--out", type=str, default=None, help="output directory")
    ap.add_argument("--skip", action="append", default=[], metavar="ARM",
                    help="arm label to leave out (repeatable). The bootstrap draws depend "
                         "only on the bar count and the fixed rng seed, never on which arms "
                         "ran, so contrasts stay comparable across runs with different sets.")
    ap.add_argument("--tag", type=str, default="", help="suffix for the output filename")
    args = ap.parse_args()

    _assert_holdout_closed()
    seeds = list(range(args.seeds))
    out_dir = Path(args.out) if args.out else OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    print(f"protocol: {EVAL_PROTOCOL.fingerprint()}")

    code_by_id = _library(args.exp)
    print(f"library: exp_{args.exp}, {len(code_by_id)} stage2-admitted factors")

    print("building TRAIN design matrix ...")
    X_tr, y_tr = _train_xy(code_by_id)
    print(f"  train rows {len(X_tr):,}  bars {X_tr.index.get_level_values(0).nunique():,}")

    print("building gate-window design matrix ...")
    X_gate, fwd_gate, gate_dates = _gate_design(code_by_id)
    print(f"  gate rows {len(X_gate):,}  bars {len(gate_dates):,} "
          f"({gate_dates[0].date()} .. {gate_dates[-1].date()})")

    # Combiner SIGN for equal_rank comes from each factor's own gate-window RankIC (П-21).
    signs = {}
    for fid in X_gate.columns:
        ic = _ic_by_bar(X_gate[fid], fwd_gate, gate_dates)
        signs[fid] = 1.0 if _nanmean(ic) >= 0 else -1.0

    # ---- fit every arm x seed, keep the per-bar IC series -------------------------------
    ic_by_arm: dict[str, np.ndarray] = {}          # arm -> mean IC series over seeds
    per_seed: dict[str, list[dict]] = {}
    fallbacks: dict[str, str] = {}

    arms = [a for a in ARMS if a.label not in set(args.skip)]
    if args.skip:
        print(f"пропускаю армы: {', '.join(args.skip)}")
    for arm in arms:
        arm_seeds = seeds if arm.stochastic else [seeds[0]]
        series = []
        per_seed[arm.label] = []
        for s in arm_seeds:
            t1 = time.time()
            if arm.mode == "equal_rank":
                comp = _equal_rank_composite(X_gate, signs)
            else:
                cmb = Combiner(mode=arm.mode, params=arm.params, seed=s,
                               feature_norm=arm.feature_norm).fit(
                    X_tr, y_tr, recency_halflife=RECENCY_HALFLIFE)
                if cmb.mode != arm.mode:
                    fallbacks[arm.label] = cmb.mode      # pre-registration §8
                comp = cmb.predict(X_gate)
            ic = _ic_by_bar(comp, fwd_gate, gate_dates)
            series.append(ic)
            per_seed[arm.label].append({"seed": s, **_summary(ic)})
            print(f"  {arm.label:20s} seed={s:<2d} rank_ic={_summary(ic)['rank_ic']:+.5f} "
                  f"({time.time()-t1:.1f}s)")
        ic_by_arm[arm.label] = _nanmean_rows(series)

    # ---- paired moving-block bootstrap over gate bars -----------------------------------
    print(f"bootstrap: {N_BOOT} resamples, blocks of {BLOCK_LEN} bars, shared draw ...")
    rng = np.random.default_rng(20260814)
    n_bars = len(gate_dates)
    boot = {mode: np.empty(N_BOOT) for mode in ic_by_arm}
    for b in range(N_BOOT):
        idx = _block_bootstrap_indices(n_bars, rng)     # one draw, applied to every arm
        for mode, ic in ic_by_arm.items():
            boot[mode][b] = _nanmean(ic[idx])

    lo_q, hi_q = (100 - CI_LEVEL) / 2, 100 - (100 - CI_LEVEL) / 2
    arms_out = {}
    for mode in ic_by_arm:
        arms_out[mode] = {
            "point": _summary(ic_by_arm[mode]),
            "ci": {"lo": float(np.percentile(boot[mode], lo_q)),
                   "hi": float(np.percentile(boot[mode], hi_q))},
            "seed_spread": {
                "n_seeds": len(per_seed[mode]),
                "rank_ic_min": float(np.min([d["rank_ic"] for d in per_seed[mode]])),
                "rank_ic_max": float(np.max([d["rank_ic"] for d in per_seed[mode]])),
            },
            "per_seed": per_seed[mode],
        }

    # Two contrast bases, both on the SAME bootstrap draws so every difference is paired:
    #   lambdarank — the pre-registered question ("is YetiRank a better ranking loss?");
    #   equal_rank — the decision-relevant one ("does any of this beat what already ships?").
    contrasts: dict[str, dict] = {}
    for base in ("lambdarank", "equal_rank"):
        for mode in ic_by_arm:
            if mode == base:
                continue
            d = boot[mode] - boot[base]
            contrasts[f"{mode}_minus_{base}"] = {
                "median": float(np.median(d)),
                "ci_lo": float(np.percentile(d, lo_q)),
                "ci_hi": float(np.percentile(d, hi_q)),
                "p_gt_0": float((d > 0).mean()),
                "excludes_zero": bool(np.percentile(d, lo_q) > 0 or np.percentile(d, hi_q) < 0),
            }

    report = {
        "preregistration": "docs/ltr_ab_preregistration.md",
        "status": "DESCRIPTIVE ONLY - does not select the live combiner (П-21)",
        "protocol_fingerprint": EVAL_PROTOCOL.fingerprint(),
        "exp": args.exp,
        "n_factors": len(code_by_id),
        "gate_window": [str(gate_dates[0].date()), str(gate_dates[-1].date())],
        "n_gate_bars": int(n_bars),
        "n_train_rows": int(len(X_tr)),
        "budget": BUDGET,
        "arm_spec": {a.label: {"mode": a.mode, "feature_norm": a.feature_norm,
                               "params": a.params, "stochastic": a.stochastic}
                     for a in arms},
        "skipped_arms": list(args.skip),
        "seeds": seeds,
        "bootstrap": {"n": N_BOOT, "block_len": BLOCK_LEN, "ci_level": CI_LEVEL},
        "primary_metric": "rank_ic",
        "arms": arms_out,
        "contrasts": contrasts,
        # Seed-averaged per-bar IC of every arm, so any further contrast can be bootstrapped
        # from this file without a 20-minute refit.
        "ic_by_bar": {mode: [None if not np.isfinite(v) else float(v) for v in ic]
                      for mode, ic in ic_by_arm.items()},
        "gate_bars": [str(d.date()) for d in gate_dates],
        "fallbacks": fallbacks,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    path = out_dir / f"ltr_ab_exp{args.exp}{('_' + args.tag) if args.tag else ''}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\nwrote {path}  ({report['elapsed_sec']}s)")

    print(f"\n{'arm':22s} {'RankIC':>9s} {'ICIR':>8s} {'CI лево':>9s} {'CI право':>9s} {'сиды min..max':>22s}")
    for mode, d in arms_out.items():
        sp = d["seed_spread"]
        rng_s = (f"{sp['rank_ic_min']:+.5f}..{sp['rank_ic_max']:+.5f}"
                 if sp["n_seeds"] > 1 else "детерминирован")
        print(f"{mode:22s} {d['point']['rank_ic']:+9.5f} {d['point']['icir']:8.3f} "
              f"{d['ci']['lo']:+9.5f} {d['ci']['hi']:+9.5f} {rng_s:>22s}")

    for base in ("lambdarank", "equal_rank"):
        print(f"\nпарная разность против {base} ({CI_LEVEL}% блочный бутстрэп, общие ресэмплы):")
        for name, c in contrasts.items():
            if not name.endswith(f"_minus_{base}"):
                continue
            verdict = "интервал НЕ накрывает 0" if c["excludes_zero"] else "интервал накрывает 0"
            print(f"  {name:36s} медиана {c['median']:+.5f}  "
                  f"[{c['ci_lo']:+.5f}, {c['ci_hi']:+.5f}]  P(>0)={c['p_gt_0']:.2f}  {verdict}")


if __name__ == "__main__":
    main()
