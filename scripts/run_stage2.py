"""Stage 2: statistical filters of report Table 4 over the evolution archive.

Sits between build_experiment.py (archive from Redis) and run_stage3.py (champion on TEST).
Every archived factor is re-executed and judged on the VAL partition, which the train-only
evolution fitness never saw:

  * behavioral look-ahead check: static source scan + prefix-replay consistency (hard gate);
  * Newey-West t-stat of the daily IC series on forward market-residual returns
    (Harvey-Liu-Zhu multiple-testing level 3.0 by default);
  * per-stock ADF stationarity of factor values and residual returns;
  * Deflated Sharpe of the factor's long-short book with n_trials = every candidate the run
    evaluated (from exp_meta.json) and the cross-trial Sharpe variance;
  * rank autocorrelation >= 0.8 (turnover discipline);
  * daily-ICIR upper bound as a too-good-to-be-true tripwire;
  * style-overlap flags against canonical momentum / reversal / volatility / beta / size /
    liquidity signals (flag-only, per the report);
  * pool-level PBO via CSCV across the candidates' val return series.

The report's literal thresholds are strict enough that a short run may admit nothing, so the
default mode falls back to the leak-clean candidates ranked by NW t-stat (loud warning);
--strict enforces the hard gates verbatim. Writes experiments/exp_<N>/stage2_report.{json,md}
and the admitted id list consumed by run_stage3.py.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))  # factor code resolves `from helper import *`

from foundation.panel_loader import load_panel
from foundation.market_series import market_return, market_clean_enabled
from foundation.eval_protocol import EVAL_PROTOCOL
from foundation.splits import SIM_START, VAL_START
from foundation.tz_walkforward import run_walkforward
from factor_research.ic_metrics import residualize_returns, ic_series, icir
from factor_research import pool
from factor_research.dedup import DEFAULT_THRESHOLD, dedup_codes
from factor_research.leakcheck import check_factor_code

EXPERIMENTS = ROOT / "experiments"


def _entrypoint(code: str):
    ns: dict = {}
    exec(compile(code, "<factor>", "exec"), ns)
    return ns["entrypoint"]


def _factor_wide(code: str, panel: pd.DataFrame) -> pd.DataFrame:
    F = _entrypoint(code)(panel)
    return F.unstack("secid") if isinstance(F, pd.Series) else F


def _load_archive(exp_id: int) -> tuple[list[dict], dict]:
    base = EXPERIMENTS / f"exp_{exp_id}"
    facs = []
    for d in sorted((base / "all_elites").iterdir()):
        if not d.is_dir():
            continue
        try:
            facs.append({"id": d.name,
                         "code": (d / "strategy.py").read_text(),
                         "metrics": json.loads((d / "metrics.json").read_text())})
        except (OSError, json.JSONDecodeError):
            continue
    meta = {}
    meta_path = base / "exp_meta.json"
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text())
        except json.JSONDecodeError:
            meta = {}
    return facs, meta


def _style_signals(panel_val: pd.DataFrame, val_dates: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    """Canonical style factors on the val grid, flattened for style_overlap.

    Momentum 12-1, 1-month reversal, 21-bar volatility, 250-bar market beta, log size,
    Amihud illiquidity: the known premia of the report's 'пересечение со стилями' row.
    """
    px = panel_val["adj_close"].unstack("secid")
    ret = panel_val["ret"].unstack("secid")
    mkt = market_return(panel_val)
    value = panel_val["value"].unstack("secid")
    close = panel_val["close"].unstack("secid")

    mom = (px.shift(21) / px.shift(252) - 1.0).rank(axis=1, pct=True)
    rev = -(px / px.shift(21) - 1.0).rank(axis=1, pct=True)
    vol = ret.rolling(21, min_periods=10).std().rank(axis=1, pct=True)
    cov = ret.rolling(250, min_periods=125).cov(mkt)
    var = mkt.rolling(250, min_periods=125).var()
    beta = cov.div(var, axis=0).rank(axis=1, pct=True)
    illiq = (ret.abs() / value.where(value > 0)).rolling(21, min_periods=10).mean().rank(axis=1, pct=True)

    styles = {"momentum": mom, "reversal": rev, "volatility": vol, "beta": beta, "liquidity": illiq}

    shares_path = ROOT / "data" / "raw" / "shares.csv"
    if shares_path.exists():
        sdf = pd.read_csv(shares_path)
        shares = dict(zip(sdf["secid"].astype(str).str.upper(),
                          pd.to_numeric(sdf["shares_out"], errors="coerce")))
        mcap = close.mul(pd.Series(shares).reindex(close.columns), axis=1)
        styles["size"] = np.log(mcap.where(mcap > 0)).rank(axis=1, pct=True)

    grid_cols = ret.columns
    return {name: w.loc[val_dates].reindex(columns=grid_cols).values.ravel()
            for name, w in styles.items()}


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage-2 statistical filters (report Table 4).")
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--top", type=int, default=0, help="cap candidates by archive fitness; 0 = all")
    ap.add_argument("--criterion", choices=["calmar", "sharpe"],
                    default=os.environ.get("ALPHA_FITNESS_METRIC", "calmar"),
                    help="selection criterion (report: Sharpe or Calmar; default Calmar)")
    # Two EXPLICIT gate regimes (feedback 2026-07-02): the relaxed exploration thresholds
    # must never be mistaken for the report-literal ones. --gates picks the preset; any
    # individual flag below still overrides its preset value.
    #   research_relaxed (default): calibrated on exp_2 so a diverse ~100-factor library
    #                               can form (t>=2.0, DSR>=0.5, ADF 0.25, autocorr>=0.7);
    #   paper_strict:               Table-4 verbatim (t>=3.0, DSR>=0.95, ADF 0.5,
    #                               autocorr>=0.8, no soft fallback) — the reporting mode.
    ap.add_argument("--gates", choices=["research_relaxed", "paper_strict"],
                    default="research_relaxed",
                    help="threshold preset; the chosen regime is stamped into the report")
    ap.add_argument("--tstat-gate", type=float, default=None,
                    help="NW t-stat admission level (relaxed 2.0 / strict 3.0)")
    ap.add_argument("--adf-alpha", type=float, default=0.05)
    ap.add_argument("--adf-pass-frac", type=float, default=None,
                    help="share of per-stock ADF passes required (relaxed 0.25 / strict 0.5)")
    ap.add_argument("--dsr-gate", type=float, default=None,
                    help="Deflated Sharpe floor (relaxed 0.5 / strict 0.95)")
    ap.add_argument("--autocorr-gate", type=float, default=None,
                    help="rank-autocorr floor (relaxed 0.7 / strict 0.8)")
    ap.add_argument("--icir-upper", type=float, default=1.0)
    ap.add_argument("--style-flag", type=float, default=0.6)
    ap.add_argument("--fallback-top", type=int, default=100,
                    help="soft mode: leak-clean candidates kept when hard gates admit nothing")
    ap.add_argument("--dedup-threshold", type=float, default=DEFAULT_THRESHOLD,
                    help="AST structural-similarity cut for near-clones (0 disables)")
    ap.add_argument("--strict", action="store_true", help="hard Table-4 gates, no fallback")
    ap.add_argument("--market", choices=["resid", "noresid"],
                    default=os.environ.get("ALPHA_MARKET_CLEAN", "resid"))
    args = ap.parse_args()

    _PRESETS = {"research_relaxed": {"tstat_gate": 2.0, "dsr_gate": 0.5,
                                     "adf_pass_frac": 0.25, "autocorr_gate": 0.7},
                "paper_strict": {"tstat_gate": pool.HLZ_TSTAT, "dsr_gate": 0.95,
                                 "adf_pass_frac": 0.5, "autocorr_gate": 0.8}}
    for key, val in _PRESETS[args.gates].items():
        if getattr(args, key) is None:
            setattr(args, key, val)
    if args.gates == "paper_strict":
        args.strict = True          # verbatim mode never soft-falls-back

    clean = market_clean_enabled(args.market)
    crit = args.criterion
    factors, meta = _load_archive(args.exp)
    # archive order: the launch criterion (fitness key when present, raw criterion otherwise)
    def _fit_of(f):
        m = f["metrics"]
        try:
            return float(m.get("fitness", m.get(crit, m.get("sharpe", -1e18))))
        except (TypeError, ValueError):
            return -1e18
    factors.sort(key=_fit_of, reverse=True)
    if args.top:
        factors = factors[:args.top]
    # Structural dedup BEFORE any evaluation: rename/nudge clones of one formula waste
    # compute and would later crowd the correlation gate. Keep the best by archive criterion.
    dup_records: dict[str, dict] = {}
    if args.dedup_threshold > 0 and len(factors) > 1:
        codes = {f["id"]: f["code"] for f in factors}
        crit_scores = {f["id"]: float(f["metrics"].get("fitness",
                       f["metrics"].get(crit, f["metrics"].get("sharpe", -1e18))))
                       for f in factors}
        _, dup_records = dedup_codes(codes, crit_scores, threshold=args.dedup_threshold)
        if dup_records:
            print(f"AST dedup: dropped {len(dup_records)} structural clone(s) "
                  f"at threshold {args.dedup_threshold:.2f}:")
            for fid, rec in dup_records.items():
                print(f"  {fid[:8]} ~ {rec['dup_of'][:8]} (sim {rec['similarity']:.2f})")
        factors = [f for f in factors if f["id"] not in dup_records]

    n_trials = int(meta.get("programs_stored", 0)) or len(factors)
    sr_var_trials = None
    sharpes_meta = meta.get("valid_sharpes_annualized") or []
    if len(sharpes_meta) > 3:
        # archive sharpes are annualized; DSR works on per-bar SR => scale variance by 1/252
        sr_var_trials = float(np.var(np.asarray(sharpes_meta, dtype=float) / math.sqrt(252.0), ddof=1))
    print(f"stage2: exp_{args.exp}, {len(factors)} candidates, n_trials={n_trials}, "
          f"market={'resid' if clean else 'raw'}, strict={args.strict}")

    # VAL panel with warmup: gate statistics live on val rows only; the ТЗ walk-forward
    # (long-only top-K book, 70/30/30 windows) produces the selection return series.
    val_panel = load_panel("val", include_warmup=True)
    ret_val = val_panel["ret"].unstack("secid")
    target_val = (residualize_returns(ret_val, market_return(val_panel),
                                      window_bars=EVAL_PROTOCOL.beta_window_bars)
                  if clean else ret_val)
    val_dates = ret_val.index[ret_val.index >= VAL_START]
    resid_val = target_val.loc[val_dates]

    # train panel: Deflated Sharpe needs the fitness-span series the candidate was bred on.
    train_panel = load_panel("train")

    styles = _style_signals(val_panel, val_dates)

    rows: dict[str, dict] = {}
    val_series: dict[str, np.ndarray] = {}
    for f in factors:
        fid = f["id"]
        try:
            leak = check_factor_code(f["code"], val_panel)
            F_val = _factor_wide(f["code"], val_panel).astype(float)
            wf_val = run_walkforward(val_panel, F_val, sim_start=VAL_START)
            # market-excess series for PBO/correlation: long-only books share the market
            # beta, comparisons must run on each factor's own selection alpha
            mkt_val = market_return(val_panel).reindex(val_dates).fillna(0.0)
            net_val = wf_val.daily["ret"].reindex(val_dates).fillna(0.0) - mkt_val

            wf_fit = run_walkforward(train_panel, _factor_wide(f["code"], train_panel),
                                     sim_start=SIM_START)
            net_fit = wf_fit.daily["ret"].fillna(0.0)

            F_val = F_val.reindex(columns=ret_val.columns).reindex(val_dates)
            rep = pool.factor_gate_report(
                F_val, resid_val, ls_returns=net_fit.values, n_trials=n_trials,
                style_signals=styles, horizon_bars=EVAL_PROTOCOL.horizon_bars,
                tstat_gate=args.tstat_gate, icir_upper=args.icir_upper,
                adf_alpha=args.adf_alpha, adf_pass_frac=args.adf_pass_frac,
                dsr_gate=args.dsr_gate, autocorr_gate=args.autocorr_gate,
                sr_var_trials=sr_var_trials, style_flag=args.style_flag,
            )
            fwd_val = resid_val.shift(-(EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars))
            rep["leak_ok"] = bool(leak["ok"])
            rep["leak_static_findings"] = leak["static_findings"]
            rep["leak_replay"] = leak["replay"]
            rep["sharpe_val"] = float(wf_val.metrics["sharpe"])
            rep["calmar_val"] = float(wf_val.metrics["calmar"])
            rep["criterion_val"] = rep[f"{crit}_val"]
            rep["mdd_val"] = float(wf_val.metrics["max_drawdown"])
            rep["pnl_val"] = float(wf_val.metrics["net_pnl"])
            rep["sortino_val"] = float(wf_val.metrics.get("sortino", float("nan")))
            rep["rank_icir_val"] = float(icir(F_val, fwd_val, method="spearman"))
            rep["rank_ic_val"] = float(ic_series(F_val, fwd_val, method="spearman").mean())
            rep["calmar_fit"] = float(wf_fit.metrics["calmar"])
            rep["sharpe_fit"] = float(wf_fit.metrics["sharpe"])
            rep["admissible"] = bool(rep["admissible"] and rep["leak_ok"])
            rows[fid] = rep
            val_series[fid] = net_val.values
        except Exception as exc:  # noqa: BLE001 - archived code is untrusted; record and skip
            rows[fid] = {"error": f"{type(exc).__name__}: {exc}", "admissible": False,
                         "leak_ok": False}
            print(f"  skip {fid[:8]}: {exc!r:.90}")

    # Pool-level PBO across candidates on val (CSCV): does picking the best in-sample
    # candidate tend to pick a below-median one out-of-sample?
    pool_pbo = float("nan")
    if len(val_series) >= 2:
        mat = np.column_stack([val_series[k] for k in sorted(val_series)])
        pool_pbo = float(pool.pbo_cscv(mat, n_blocks=16))
    pbo_pass = bool(pool_pbo < 0.5) if np.isfinite(pool_pbo) else False

    hard_admitted = [fid for fid, r in rows.items() if r.get("admissible")]
    mode = "strict" if args.strict else "soft"
    if hard_admitted or args.strict:
        admitted = hard_admitted
    else:
        clean_rows = [(fid, r) for fid, r in rows.items()
                      if r.get("leak_ok") and not r.get("error")
                      and r.get("icir_band_pass", True) and r.get("autocorr_pass", False)]
        clean_rows.sort(key=lambda kv: kv[1].get("ic_tstat_nw", -1e18), reverse=True)
        admitted = [fid for fid, _ in clean_rows[:args.fallback_top]]
        mode = "soft-fallback"
        print(f"WARNING: no candidate clears the hard Table-4 gates; "
              f"falling back to top {len(admitted)} leak-clean by NW t-stat.")

    out_dir = EXPERIMENTS / f"exp_{args.exp}"
    report = {
        "params": {k: getattr(args, k.replace("-", "_")) for k in
                   ("tstat_gate", "adf_alpha", "adf_pass_frac", "dsr_gate", "autocorr_gate",
                    "icir_upper", "style_flag", "strict")} | {
            "criterion": crit,
            "n_trials": n_trials, "sr_var_trials": sr_var_trials,
            "market_clean": "resid" if clean else "noresid",
            "protocol": EVAL_PROTOCOL.fingerprint()},
        "pool_pbo": pool_pbo, "pool_pbo_pass": pbo_pass,
        "mode": mode, "gates": args.gates, "admitted": admitted, "hard_admitted": hard_admitted,
        "thresholds": {"tstat": args.tstat_gate, "dsr": args.dsr_gate,
                       "adf_pass_frac": args.adf_pass_frac, "autocorr": args.autocorr_gate},
        "structural_duplicates": dup_records,
        "factors": rows,
    }
    (out_dir / "stage2_report.json").write_text(json.dumps(report, indent=2, default=float))

    banner = ("PAPER_STRICT (Table-4 verbatim)" if args.gates == "paper_strict"
              else "RESEARCH_RELAXED — exploration thresholds, NOT the report-literal gates")
    lines = [f"# Stage 2 report: exp_{args.exp}", "",
             f"- **GATE REGIME: {banner}** "
             f"(t>={args.tstat_gate}, DSR>={args.dsr_gate}, ADF>={args.adf_pass_frac}, "
             f"autocorr>={args.autocorr_gate})",
             f"- candidates: {len(rows)}; n_trials (DSR): {n_trials}; criterion: {crit}",
             f"- pool PBO (CSCV, val): {pool_pbo:.3f} ({'pass' if pbo_pass else 'FAIL'} < 0.5)",
             f"- mode: {mode}; admitted: {len(admitted)}", "",
             f"| id | leak | t_NW(val) | ICIR(val) | ADF | DSR(tv) | autocorr | style | {crit}(val) | admissible |",
             "|----|------|-----------|-----------|-----|---------|----------|-------|-------------|------------|"]
    for fid, r in sorted(rows.items(), key=lambda kv: kv[1].get("ic_tstat_nw", -1e18), reverse=True):
        if r.get("error"):
            lines.append(f"| {fid[:8]} | ERR | {r['error'][:60]} | | | | | | | no |")
            continue
        style_flags = [k.replace("style_overlap_", "") for k, v in r.items()
                       if k.startswith("style_overlap_") and v]
        lines.append(
            f"| {fid[:8]} | {'ok' if r['leak_ok'] else 'LEAK'} | {r['ic_tstat_nw']:+.2f} | "
            f"{r['icir']:+.3f} | {'ok' if r['adf_pass'] else 'no'} | {r['deflated_sharpe']:.2f} | "
            f"{r['rank_autocorr']:.3f} | {','.join(style_flags) or '-'} | "
            f"{r['criterion_val']:+.3f} | {'YES' if fid in admitted else 'no'} |")
    (out_dir / "stage2_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:14]))
    print(f"\nwrote {out_dir}/stage2_report.json and .md; admitted {len(admitted)} factors")


if __name__ == "__main__":
    main()
