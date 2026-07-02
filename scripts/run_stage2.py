"""Stage 2: statistical filters of report Table 4 over the evolution archive.

Sits between build_experiment.py (archive from Redis) and run_stage3.py (champion on TEST).
Every archived factor is re-executed and judged on the VAL partition, which the train-only
evolution fitness never saw:

  * behavioral look-ahead check: static source scan + prefix-replay consistency (hard gate);
  * Newey-West t-stat of the daily IC series on forward market-residual returns
    (Harvey-Liu-Zhu multiple-testing level 3.0 by default);
  * IC-stability (sign consistency across years + rolling windows) — replaced the
    per-stock ADF of factor levels in the admissible conjunction 2026-07-02 (ADF tests a
    property ranking is invariant to and anti-selected persistent factors; kept as a
    reported diagnostic);
  * Deflated Sharpe of the V1 selection series with n_trials = EFFECTIVE trials
    (participation ratio of the candidates' correlation spectrum — clones and family
    members are discounted) and the cross-candidate val-Sharpe variance;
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
from foundation.splits import SIM_START, V1_END, V2_START, VAL_START
from foundation.tz_walkforward import book_side, run_walkforward, selection_series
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
    ap.add_argument("--icir-upper", type=float, default=0.6,
                    help="daily-ICIR tripwire (on 49 names the old 1.0 could never fire)")
    ap.add_argument("--fdr-q", type=float, default=0.10,
                    help="Benjamini-Hochberg FDR level for the relaxed-mode IC gate")
    ap.add_argument("--style-flag", type=float, default=0.6)
    ap.add_argument("--book", choices=["long_only", "long_short"], default=None,
                    help="selection book; default follows ALPHA_BOOK so gates can't "
                         "silently diverge from the fitness/champion book")
    ap.add_argument("--allow-fallback", action="store_true",
                    help="permit the soft fallback (top-N leak-clean by t) when the hard "
                         "gates admit nothing; pre-registered runs must NOT set this")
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
    if args.book:
        os.environ["ALPHA_BOOK"] = "long_short" if args.book == "long_short" else "long"
    book = book_side()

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

    # V1 panel rows only (anti-reuse split, registered deviation): every stage-2
    # statistic and every series stage-3 consumes for library formation lives on
    # V1 = 2020..2022; V2 (2023) is reserved for the combiner race / champion ordering.
    val_panel = load_panel("val", include_warmup=True)
    ret_val = val_panel["ret"].unstack("secid")
    target_val = (residualize_returns(ret_val, market_return(val_panel),
                                      window_bars=EVAL_PROTOCOL.beta_window_bars)
                  if clean else ret_val)
    val_dates = ret_val.index[(ret_val.index >= VAL_START) & (ret_val.index <= V1_END)]
    resid_val = target_val.loc[val_dates]
    mkt_val = market_return(val_panel).reindex(val_dates).fillna(0.0)

    styles = _style_signals(val_panel, val_dates)

    # PASS 1 — per candidate: leak check, V1 walk-forward book, book-aware selection
    # series. The cross-candidate quantities the DSR needs (effective trial count,
    # val-Sharpe dispersion) only exist after this pass, hence two passes.
    rows: dict[str, dict] = {}
    val_series: dict[str, np.ndarray] = {}
    pass1: dict[str, dict] = {}
    for f in factors:
        fid = f["id"]
        try:
            leak = check_factor_code(f["code"], val_panel)
            F_val = _factor_wide(f["code"], val_panel).astype(float)
            wf_val = run_walkforward(val_panel, F_val, sim_start=VAL_START, sim_stop=V1_END)
            sel = selection_series(wf_val.daily, mkt_val, book).reindex(val_dates).fillna(0.0)
            pass1[fid] = {"leak": leak, "wf": wf_val,
                          "F_val": F_val.reindex(columns=ret_val.columns).reindex(val_dates)}
            val_series[fid] = sel.values
        except Exception as exc:  # noqa: BLE001 - archived code is untrusted; record and skip
            rows[fid] = {"error": f"{type(exc).__name__}: {exc}", "admissible": False,
                         "leak_ok": False}
            print(f"  skip {fid[:8]}: {exc!r:.90}")

    # Value-level dedup: AST-different twins with (near-)identical signals survive the
    # structural filter but are one trial and one library slot. |corr| >= 0.995 on the
    # stacked V1 factor values; the earlier (higher archive fitness) twin is kept.
    kept_order = [f["id"] for f in factors if f["id"] in pass1]
    value_dups: dict[str, str] = {}
    for i, a in enumerate(kept_order):
        if a in value_dups:
            continue
        va = pass1[a]["F_val"].values.ravel()
        for b in kept_order[i + 1:]:
            if b in value_dups:
                continue
            vb = pass1[b]["F_val"].values.ravel()
            m = np.isfinite(va) & np.isfinite(vb)
            if m.sum() < 100:
                continue
            c = np.corrcoef(va[m], vb[m])[0, 1]
            if np.isfinite(c) and abs(c) >= 0.995:
                value_dups[b] = a
    for b, a in value_dups.items():
        print(f"  value-dedup: {b[:8]} ~ {a[:8]} (|corr|>=0.995)")
        pass1.pop(b, None)
        val_series.pop(b, None)

    # Honest multiplicity for the DSR: effective independent trials from the candidates'
    # V1 series correlation structure, and val-Sharpe dispersion across ALL candidates
    # (the archive-survivor sharpes from exp_meta are validity-truncated from below).
    per_bar_sharpes = []
    for fid in val_series:
        s = val_series[fid]
        sd = float(np.std(s, ddof=1))
        per_bar_sharpes.append(float(np.mean(s)) / sd if sd > 1e-12 else 0.0)
    if len(val_series) >= 2:
        n_eff = pool.effective_trials(np.column_stack(list(val_series.values())))
        if len(per_bar_sharpes) > 3:
            sr_var_trials = float(np.var(np.asarray(per_bar_sharpes), ddof=1))
        # DSR multiplicity = number of correlation clusters at 0.70 (score-free count;
        # representatives are re-picked by NW t after pass 2). The participation ratio
        # collapses under the candidates' common variance (112 books -> 2.4 on exp_3)
        # and is kept as a diagnostic, not as the trial count.
        _reps0, _ = pool.cluster_library(val_series, {fid: 0.0 for fid in val_series},
                                         corr_cut=0.70, max_clusters=10 ** 6)
        n_clusters_dsr = len(_reps0)
    else:
        n_eff = float(max(1, len(val_series)))
        n_clusters_dsr = len(val_series)
    n_trials_dsr = max(2, int(n_clusters_dsr))
    print(f"multiplicity: {len(val_series)} candidates -> {n_clusters_dsr} corr-clusters "
          f"(DSR n={n_trials_dsr}); participation ratio {n_eff:.1f}; book={book}")

    # PASS 2 — gate battery per candidate on the V1 selection series.
    fwd_val = resid_val.shift(-(EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars))
    for f in factors:
        fid = f["id"]
        if fid not in pass1:
            continue
        try:
            leak, wf_val, F_val = pass1[fid]["leak"], pass1[fid]["wf"], pass1[fid]["F_val"]
            rep = pool.factor_gate_report(
                F_val, resid_val, ls_returns=val_series[fid], n_trials=n_trials_dsr,
                style_signals=styles, horizon_bars=EVAL_PROTOCOL.horizon_bars,
                tstat_gate=args.tstat_gate, icir_upper=args.icir_upper,
                adf_alpha=args.adf_alpha, adf_pass_frac=args.adf_pass_frac,
                dsr_gate=args.dsr_gate, autocorr_gate=args.autocorr_gate,
                sr_var_trials=sr_var_trials, style_flag=args.style_flag,
            )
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
            # fitness-span diagnostics come from the archive metrics (the extra TRAIN
            # walk-forward per candidate bought nothing: DSR now lives on V1)
            am = f.get("metrics", {})
            rep["calmar_fit"] = float(am.get("calmar", float("nan")))
            rep["sharpe_fit"] = float(am.get("sharpe", float("nan")))
            rep["admissible"] = bool(rep["admissible"] and rep["leak_ok"])
            rows[fid] = rep
        except Exception as exc:  # noqa: BLE001
            rows[fid] = {"error": f"{type(exc).__name__}: {exc}", "admissible": False,
                         "leak_ok": False}
            print(f"  skip {fid[:8]}: {exc!r:.90}")

    # Relaxed-mode multiplicity: Benjamini-Hochberg FDR across the candidate battery on
    # one-sided NW p-values (a fixed t>=2 across ~100+ candidates admits ~3 false
    # positives under the null). paper_strict keeps the HLZ 3.0 constant instead.
    if args.gates == "research_relaxed":
        pvals = {fid: r["ic_pval_nw"] for fid, r in rows.items()
                 if not r.get("error") and "ic_pval_nw" in r}
        fdr_keep = pool.bh_fdr(pvals, q=args.fdr_q)
        for fid, r in rows.items():
            r["fdr_pass"] = fid in fdr_keep
            if r.get("admissible") and fid not in fdr_keep:
                r["admissible"] = False

    # Pool-level PBO (CSCV) on cluster MEDOIDS: with near-clone columns the in-sample
    # argmax's out-of-sample rank is held up mechanically by its family, so the full
    # matrix understates selection risk. One representative per correlation cluster
    # (cut 0.70, by NW t) is the honest column set; the full-matrix value is reported
    # alongside for continuity.
    pool_pbo = pool_pbo_full = float("nan")
    n_clusters = 0
    if len(val_series) >= 2:
        mat_full = np.column_stack([val_series[k] for k in sorted(val_series)])
        pool_pbo_full = float(pool.pbo_cscv(mat_full, n_blocks=16))
        t_scores = {fid: rows.get(fid, {}).get("ic_tstat_nw", -1e18) for fid in val_series}
        medoids, cluster_assign = pool.cluster_library(
            val_series, t_scores, corr_cut=0.70, max_clusters=10 ** 6)
        n_clusters = len(medoids)
        for fid, r in rows.items():
            if fid in cluster_assign:
                r["corr_cluster"] = cluster_assign[fid]
        if len(medoids) >= 2:
            mat_med = np.column_stack([val_series[k] for k in medoids])
            pool_pbo = float(pool.pbo_cscv(mat_med, n_blocks=16))
        else:
            pool_pbo = pool_pbo_full
    pbo_pass = bool(pool_pbo < 0.5) if np.isfinite(pool_pbo) else False

    hard_admitted = [fid for fid, r in rows.items() if r.get("admissible")]
    mode = "strict" if args.strict else "soft"
    admitted = hard_admitted
    if args.gates == "paper_strict" and not pbo_pass:
        # in the verbatim reporting regime an overfit pool fails wholesale
        print(f"PAPER_STRICT: pool PBO {pool_pbo:.2f} >= 0.5 — admitting nothing.")
        admitted = []
        mode = "strict-pbo-fail"
    elif not hard_admitted and not args.strict:
        if args.allow_fallback:
            clean_rows = [(fid, r) for fid, r in rows.items()
                          if r.get("leak_ok") and not r.get("error")
                          and r.get("icir_band_pass", True) and r.get("autocorr_pass", False)]
            clean_rows.sort(key=lambda kv: kv[1].get("ic_tstat_nw", -1e18), reverse=True)
            admitted = [fid for fid, _ in clean_rows[:args.fallback_top]]
            mode = "soft-fallback"
            print(f"WARNING: no candidate clears the hard gates; --allow-fallback given — "
                  f"taking top {len(admitted)} leak-clean by NW t-stat.")
        else:
            print("no candidate clears the hard gates and --allow-fallback is not set: "
                  "admitting nothing (pre-registered discipline).")

    out_dir = EXPERIMENTS / f"exp_{args.exp}"
    report = {
        "params": {k: getattr(args, k.replace("-", "_")) for k in
                   ("tstat_gate", "adf_alpha", "adf_pass_frac", "dsr_gate", "autocorr_gate",
                    "icir_upper", "fdr_q", "style_flag", "strict")} | {
            "criterion": crit, "book": book,
            "selection_span": f"{val_dates[0].date()}..{val_dates[-1].date()} (V1)",
            "n_trials_archive": n_trials, "n_eff": n_eff, "n_trials_dsr": n_trials_dsr,
            "sr_var_trials": sr_var_trials,
            "market_clean": "resid" if clean else "noresid",
            "protocol": EVAL_PROTOCOL.fingerprint()},
        "value_duplicates": value_dups, "n_corr_clusters": n_clusters,
        "pool_pbo": pool_pbo, "pool_pbo_full": pool_pbo_full, "pool_pbo_pass": pbo_pass,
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
             f"(t>={args.tstat_gate} + FDR q<={args.fdr_q} [relaxed], DSR>={args.dsr_gate}, "
             f"IC-stability, autocorr>={args.autocorr_gate}; ADF diagnostic-only)",
             f"- book: {book}; selection span: V1 {val_dates[0].date()}..{val_dates[-1].date()} "
             f"(V2 2023 reserved for the combiner race)",
             f"- candidates: {len(rows)}; archive trials: {n_trials}; "
             f"corr-clusters (DSR n): {n_trials_dsr}; participation ratio: {n_eff:.1f}; "
             f"criterion: {crit}",
             f"- pool PBO (CSCV, {n_clusters} cluster medoids): {pool_pbo:.3f} "
             f"({'pass' if pbo_pass else 'FAIL'} < 0.5); full-matrix: {pool_pbo_full:.3f}",
             f"- mode: {mode}; admitted: {len(admitted)}", "",
             f"| id | leak | t_NW(v1) | stab | DSR(v1) | autocorr | style | {crit}(v1) | admissible |",
             "|----|------|----------|------|---------|----------|-------|------------|------------|"]
    for fid, r in sorted(rows.items(), key=lambda kv: kv[1].get("ic_tstat_nw", -1e18), reverse=True):
        if r.get("error"):
            lines.append(f"| {fid[:8]} | ERR | {r['error'][:60]} | | | | | | no |")
            continue
        style_flags = [k.replace("style_overlap_", "") for k, v in r.items()
                       if k.startswith("style_overlap_") and v]
        lines.append(
            f"| {fid[:8]} | {'ok' if r['leak_ok'] else 'LEAK'} | {r['ic_tstat_nw']:+.2f} | "
            f"{'ok' if r.get('stability_pass') else 'no'} | {r['deflated_sharpe']:.2f} | "
            f"{r['rank_autocorr']:.3f} | {','.join(style_flags) or '-'} | "
            f"{r['criterion_val']:+.3f} | {'YES' if fid in admitted else 'no'} |")
    (out_dir / "stage2_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:14]))
    print(f"\nwrote {out_dir}/stage2_report.json and .md; admitted {len(admitted)} factors")


if __name__ == "__main__":
    main()
