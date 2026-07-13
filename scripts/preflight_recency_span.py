"""Pre-flight #2: does moving the FITNESS SPAN forward restore transfer?

Pre-flight #1 (fitness_calibration.json) showed recency-RankICIR computed on the
2014-2019 train span still carries ~zero rank information about V1/V2 for the exp_9
population. Adjacent windows DO transfer (V1->V2 rho ~0.71), so the candidate repair is
moving the fitness span forward. This script simulates that repair on the archived exp_9
factors without any new evolution:

For each unique stage-2 factor, compute the daily RankIC series over train+val ONCE,
then measure, for several fitness-span cutoffs, the Spearman between
  fitness'(cutoff) = recency-ICIR of the IC series up to the cutoff (half-life 252)
and the OUT-OF-SPAN outcome = mean RankIC over the two years after the cutoff.

Cutoffs: 2019-12-31 (current contour, expect ~0), 2020-12-31, 2021-12-31 (proposed:
fitness through 2021, gates on 2022-2023), plus the degenerate 2022-12-31.

Usage: env PYTHONPATH=src .venv/bin/python scripts/preflight_recency_span.py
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
from alpha_factors.validate import _recency_icir  # noqa: E402
import run_stage3 as s3  # noqa: E402

EXP = 9
CUTOFFS = ("2019-12-31", "2020-12-31", "2021-12-31", "2022-12-31")
OUT = ROOT / "experiments" / f"exp_{EXP}" / "diagnostics" / "recency_span_preflight.json"


def main() -> None:
    facs, _meta, stage2 = s3._load_factors(EXP)
    s2f = stage2["factors"]

    panel = load_panel("train_val")
    ret = panel["ret"].unstack("secid")
    target = residualize_returns(ret, market_return(panel),
                                 window_bars=EVAL_PROTOCOL.beta_window_bars) \
        if market_clean_enabled() else ret
    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    fwd = target.shift(-skip)

    ics_by_id: dict[str, pd.Series] = {}
    errors = []
    for i, kid in enumerate(s2f):
        if kid not in facs:
            continue
        try:
            F = s3._factor_wide(facs[kid]["code"], panel).reindex(columns=ret.columns)
            ics_by_id[kid] = ic_series(F, fwd, method="spearman")
        except Exception as exc:  # noqa: BLE001
            errors.append({"id": kid, "error": repr(exc)[:120]})
        if (i + 1) % 25 == 0:
            print(f"  {i + 1}/{len(s2f)} evaluated")
    print(f"IC series for {len(ics_by_id)} factors, {len(errors)} errors")

    out: dict = {"n": len(ics_by_id), "errors": errors, "cutoffs": {}}
    for cut in CUTOFFS:
        cut_ts = pd.Timestamp(cut)
        horizon_end = cut_ts + pd.DateOffset(years=2)
        rows = []
        for kid, ics in ics_by_id.items():
            fit_part = ics[ics.index <= cut_ts]
            outcome_part = ics[(ics.index > cut_ts) & (ics.index <= horizon_end)]
            if len(fit_part) < 100 or len(outcome_part) < 100:
                continue
            sd = float(outcome_part.std())
            rows.append({
                "id": kid,
                "fitness_rec": float(_recency_icir(fit_part, 252.0)),
                "fitness_plain": float(fit_part.mean() / fit_part.std() * np.sqrt(252))
                if float(fit_part.std()) > 1e-12 else np.nan,
                "outcome_ic": float(outcome_part.mean()),
                "outcome_icir": float(outcome_part.mean() / sd * np.sqrt(252))
                if sd > 1e-12 else np.nan,
            })
        df = pd.DataFrame(rows)
        rec: dict = {"n": int(len(df))}
        for x in ("fitness_rec", "fitness_plain"):
            for y in ("outcome_ic", "outcome_icir"):
                sub = df[[x, y]].dropna()
                rho = float(sps.spearmanr(sub[x], sub[y])[0]) if len(sub) >= 10 \
                    else float("nan")
                rec[f"{x}->{y}"] = rho
        top = df.nlargest(16, "fitness_rec")
        rec["top16_outcome_ic"] = float(top["outcome_ic"].mean())
        rec["all_outcome_ic"] = float(df["outcome_ic"].mean())
        out["cutoffs"][cut] = rec
        print(f"cutoff {cut}: n={rec['n']} "
              f"rec->ic rho={rec['fitness_rec->outcome_ic']:+.3f} "
              f"rec->icir rho={rec['fitness_rec->outcome_icir']:+.3f} "
              f"plain->ic rho={rec['fitness_plain->outcome_ic']:+.3f} "
              f"top16 outcome IC={rec['top16_outcome_ic']:+.4f} "
              f"(pool mean {rec['all_outcome_ic']:+.4f})")

    OUT.write_text(json.dumps(out, indent=2, default=float))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
