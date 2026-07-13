"""Pre-flight for the exp_12 candidate fitness: recency-Martin of the tail-signal overlay.

fitness_A = recency-weighted mean of half-year-block Martin ratios (UPI = ann_ret / Ulcer)
            of the HONEST overlay (tail-signal LS, T+2 execution, 3 bps, spread carry)
            - lambda_d * recency-weighted std of block UPIs
            - 0.005 * annual gross turnover
computed on data through a cutoff; the OUT-OF-SPAN outcomes over the following 2 years:
  * mean RankIC (signal quality),
  * overlay annualized return and Martin (PnL quality — what this fitness optimizes for).

Cutoffs 2019-12-31 (old contour) and 2021-12-31 (exp_11 contour). Benchmark to beat:
the ricir fitness transferred at rho +0.585 (cutoff 2021 -> 2022-23 IC).

Usage: env PYTHONPATH=src .venv/bin/python scripts/preflight_martin_fitness.py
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
from alpha_factors.validate import _signal_weights_wide  # noqa: E402
from factor_portfolio import ls_frictions as fr  # noqa: E402
import run_stage3 as s3  # noqa: E402

EXP = 9
TAIL = 0.2
FEE = 0.0003
BLOCK = 126                       # half-year blocks
HALFLIFE_BLOCKS = 2.0             # ~252 bars, consistent with the ricir half-life
LAMBDA_D = (0.0, 0.25, 0.5)       # dispersion-penalty sweep
CUTOFFS = ("2019-12-31", "2021-12-31")
OUT = ROOT / "experiments" / f"exp_{EXP}" / "diagnostics" / "martin_fitness_preflight.json"


def overlay_net(F: pd.DataFrame, ret: pd.DataFrame, listed: pd.DataFrame,
                panel: pd.DataFrame) -> tuple[pd.Series, float]:
    """Honest tail-signal overlay: T+2 fills, 3 bps on |dw|, spread carry on shorts."""
    w = _signal_weights_wide(F, listed, TAIL)
    exec_w = w.shift(EVAL_PROTOCOL.exec_lag_bars).fillna(0.0)
    gross = (exec_w * ret.fillna(0.0)).sum(axis=1)
    dw = (exec_w - exec_w.shift(1).fillna(0.0)).abs().sum(axis=1)
    carry = fr.short_carry_cost(exec_w, panel)          # spread-only (overlay view)
    net = gross - FEE * dw - carry.reindex(gross.index).fillna(0.0)
    turn_ann = float(dw.iloc[1:].mean() * 252.0)
    return net, turn_ann


def block_upis(net: pd.Series) -> np.ndarray:
    """UPI per half-year block, NEWEST LAST; partial oldest block dropped."""
    v = net.dropna().values
    n_blocks = len(v) // BLOCK
    if n_blocks < 2:
        return np.array([])
    v = v[len(v) - n_blocks * BLOCK:]
    upis = []
    for b in range(n_blocks):
        r = v[b * BLOCK:(b + 1) * BLOCK]
        path = np.cumprod(1.0 + r)
        if path[-1] <= 0:
            upis.append(-10.0)
            continue
        ann = path[-1] ** (252.0 / BLOCK) - 1.0
        peak = np.maximum.accumulate(path)
        ulcer = float(np.sqrt(np.mean(((path - peak) / peak) ** 2)))
        upis.append(float(np.clip(ann / ulcer, -10.0, 10.0)) if ulcer > 1e-6 else 0.0)
    return np.asarray(upis)


def martin_fitness(net: pd.Series, turn_ann: float, lam_d: float) -> float:
    upis = block_upis(net)
    if len(upis) < 2:
        return float("nan")
    age = np.arange(len(upis), dtype=float)[::-1]        # newest block age 0
    w = 0.5 ** (age / HALFLIFE_BLOCKS)
    mu = float(np.average(upis, weights=w))
    sd = float(np.sqrt(np.average((upis - mu) ** 2, weights=w)))
    return mu - lam_d * sd - 0.005 * turn_ann


def main() -> None:
    facs, _meta, stage2 = s3._load_factors(EXP)
    s2f = stage2["factors"]

    panel = load_panel("train_val")
    ret = panel["ret"].unstack("secid")
    listed = ret.notna()
    target = residualize_returns(ret, market_return(panel),
                                 window_bars=EVAL_PROTOCOL.beta_window_bars) \
        if market_clean_enabled() else ret
    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    fwd = target.shift(-skip)

    rows, errors = [], []
    for i, kid in enumerate(s2f):
        if kid not in facs:
            continue
        try:
            F = s3._factor_wide(facs[kid]["code"], panel).reindex(columns=ret.columns)
            net, _ = overlay_net(F, ret, listed, panel)
            ics = ic_series(F, fwd, method="spearman")
            rec: dict = {"id": kid}
            for cut in CUTOFFS:
                cut_ts = pd.Timestamp(cut)
                end = cut_ts + pd.DateOffset(years=2)
                net_fit = net[net.index <= cut_ts]
                w_fit = _signal_weights_wide(
                    F[F.index <= cut_ts], listed[listed.index <= cut_ts], TAIL)
                exec_w = w_fit.shift(EVAL_PROTOCOL.exec_lag_bars).fillna(0.0)
                turn_fit = float((exec_w - exec_w.shift(1).fillna(0.0))
                                 .abs().sum(axis=1).iloc[1:].mean() * 252.0)
                for lam in LAMBDA_D:
                    rec[f"fit_martin_l{lam}_{cut[:4]}"] = martin_fitness(
                        net_fit, turn_fit, lam)
                out_net = net[(net.index > cut_ts) & (net.index <= end)]
                out_ic = ics[(ics.index > cut_ts) & (ics.index <= end)]
                path = (1.0 + out_net.fillna(0.0)).cumprod()
                rec[f"out_ic_{cut[:4]}"] = float(out_ic.mean()) if len(out_ic) > 100 else np.nan
                rec[f"out_ann_{cut[:4]}"] = float(
                    path.iloc[-1] ** (252.0 / len(path)) - 1.0) if len(path) > 100 else np.nan
                upis_out = block_upis(out_net)
                rec[f"out_martin_{cut[:4]}"] = float(upis_out.mean()) if len(upis_out) else np.nan
            rows.append(rec)
        except Exception as exc:  # noqa: BLE001
            errors.append({"id": kid, "error": repr(exc)[:120]})
        if (i + 1) % 25 == 0:
            print(f"  {i + 1}/{len(s2f)}", flush=True)
    df = pd.DataFrame(rows)
    print(f"evaluated {len(df)}, errors {len(errors)}")

    out: dict = {"n": len(df), "errors": errors, "transfer": {}}
    for cut in CUTOFFS:
        y4 = cut[:4]
        for lam in LAMBDA_D:
            x = f"fit_martin_l{lam}_{y4}"
            for y in (f"out_ic_{y4}", f"out_ann_{y4}", f"out_martin_{y4}"):
                sub = df[[x, y]].dropna()
                rho = float(sps.spearmanr(sub[x], sub[y])[0]) if len(sub) >= 10 else float("nan")
                out["transfer"][f"{x}->{y}"] = {"rho": rho, "n": int(len(sub))}
        line = "  ".join(
            f"l{lam}: ic={out['transfer'][f'fit_martin_l{lam}_{y4}->out_ic_{y4}']['rho']:+.3f} "
            f"ann={out['transfer'][f'fit_martin_l{lam}_{y4}->out_ann_{y4}']['rho']:+.3f} "
            f"martin={out['transfer'][f'fit_martin_l{lam}_{y4}->out_martin_{y4}']['rho']:+.3f}"
            for lam in LAMBDA_D)
        print(f"cutoff {cut}: {line}", flush=True)

    out["per_factor"] = json.loads(df.to_json(orient="records"))
    OUT.write_text(json.dumps(out, indent=2, default=float))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
