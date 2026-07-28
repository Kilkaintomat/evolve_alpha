"""Post-mortem diagnostics for a finished experiment (artifacts-only, no evolution rerun).

Answers, with numbers, WHY the holdout looks bad:

  transfer     D2/D3: does the evolution fitness (fit-span Calmar) predict the selection
               window at all? Spearman/Kendall over every {fit metric} x {V1 metric} pair
               on the archived factors, decile table, fresh V2 (2023) RankIC per factor,
               and — for the ALREADY-BURNED admitted ids + composite only — holdout RankIC.
  ls-ladder    D1: decompose the gap between the idealized LS diagnostic (resid returns,
               no carry, no short-dividend gap, raw Sharpe) and the tradable ТЗ book.
               Each rung changes exactly one thing; L3s (continuous signal weights, raw
               returns, honest frictions) is the decision-tree headline.
  champion     D4: rerun the stored champion walk-forward with the instrumented tz_sim,
               verify the equity path reproduces bit-for-bit, and decompose daily PnL into
               price / RUONIA / dividends / borrow / fees.
  sensitivity  D5: cheap fixed-parameter reruns of the composite — the target signal-LS
               book with EMA-smoothed scores and trade thresholds (calibrates the Phase-B
               turnover penalty), plus small-top-K reference runs.
  report       assemble diagnostics into diagnostic_report.md with the decision tree.

Usage:
  env PYTHONPATH=src .venv/bin/python scripts/diagnose_experiment.py --exp 9 all
  env PYTHONPATH=src .venv/bin/python scripts/diagnose_experiment.py --exp 9 transfer

Holdout hygiene: every holdout computation here is restricted to the composite and the
Stage-2 admitted ids, which the champion run already exposed to 2024+. These numbers are
post-mortem forensics; they must never feed a future selection.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))  # factor code: `from helper import *`
sys.path.insert(0, str(ROOT / "scripts"))

from scipy import stats as sps  # noqa: E402

from foundation.panel_loader import load_panel  # noqa: E402
from foundation.holdout_lock import require_unlocked  # noqa: E402
from foundation.market_series import market_return, market_clean_enabled  # noqa: E402
from foundation.eval_protocol import EVAL_PROTOCOL  # noqa: E402
from foundation.splits import (SIM_START, VAL_START, VAL_END,  # noqa: E402
                               TEST_START)
from foundation.scoring import calmar_from_path, sharpe_from_returns  # noqa: E402
from foundation.tz_walkforward import run_walkforward, tz_metrics  # noqa: E402
from factor_research.ic_metrics import residualize_returns, ic_series, icir  # noqa: E402
from factor_portfolio.backtest import run_long_short  # noqa: E402
from factor_portfolio.tz_sim import TZParams, simulate_span  # noqa: E402
from factor_portfolio import ls_frictions as fr  # noqa: E402

import run_stage3 as s3  # noqa: E402  (reuses _load_factors/_factor_wide/_composite_on_panel)

SKIP = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars   # decide t -> earn t+2

FIT_KEYS = ("fitness", "calmar", "sharpe", "net_pnl", "rank_ic", "rank_icir", "icir",
            "ic_tstat", "factor_autocorr", "complexity_score")
V1_KEYS = ("calmar_val", "sharpe_val", "pnl_val", "rank_ic_val", "rank_icir_val",
           "ic_tstat_nw", "ic_mean", "icir", "deflated_sharpe")
FOCUS_PAIRS = (("fit_fitness", "v1_calmar_val"), ("fit_fitness", "v1_rank_icir_val"),
               ("fit_calmar", "v1_calmar_val"), ("fit_rank_ic", "v1_rank_ic_val"),
               ("fit_rank_icir", "v1_rank_icir_val"), ("fit_rank_icir", "v1_calmar_val"))


def _exp_dir(exp: int) -> Path:
    return ROOT / "experiments" / f"exp_{exp}"


def _out_dir(exp: int) -> Path:
    d = _exp_dir(exp) / "diagnostics"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _write(exp: int, name: str, payload: dict) -> None:
    p = _out_dir(exp) / name
    p.write_text(json.dumps(payload, indent=2, default=float))
    print(f"wrote {p}")


def _load_champion(exp: int) -> dict | None:
    card_path = _exp_dir(exp) / "champion" / "test_metrics.json"
    if not card_path.exists():
        return None
    card = json.loads(card_path.read_text())
    facs, _meta, stage2 = s3._load_factors(exp)
    missing = [fid for fid in card["library"] if fid not in facs]
    if missing:
        raise RuntimeError(f"library ids missing from all_elites: {missing}")
    return {"card": card,
            "code_by_id": {fid: facs[fid]["code"] for fid in card["library"]},
            "weights": card["library_val_icir"],
            "book": card.get("book", "long_short"),
            "facs": facs, "stage2": stage2}


def _composite(champ: dict, panel: pd.DataFrame) -> pd.DataFrame:
    assert champ["card"].get("combiner_mode", "ic_blend") == "ic_blend", \
        "diagnostics only reconstruct the ic_blend composite"
    return s3._composite_on_panel("ic_blend", panel, champ["code_by_id"],
                                  champ["weights"], None)


def _ruonia_series(panel: pd.DataFrame) -> pd.Series:
    dates = panel.index.get_level_values("begin").unique().sort_values()
    return fr.ruonia_daily(panel, dates)


def _beta(net: pd.Series, panel: pd.DataFrame) -> float:
    mkt = market_return(panel).reindex(net.index).fillna(0.0)
    if len(net) <= 5 or float(mkt.values.var()) <= 0:
        return float("nan")
    return float(np.cov(net.values, mkt.values, ddof=1)[0, 1] / mkt.values.var())


def _net_card(net: pd.Series, panel: pd.DataFrame, start, *,
              turnover: pd.Series | None = None, note: str = "") -> dict:
    """Metric card for an overlay (dollar-neutral) return series from *start* on.

    sharpe_raw for a dollar-neutral overlay is directly comparable to the tz_sim
    excess-over-RUONIA Sharpe (the overlay has no cash leg; see ls_frictions docstring).
    """
    net = net[net.index >= start].fillna(0.0)
    path = (1.0 + net).cumprod()
    card = {"sharpe": float(sharpe_from_returns(net.values)),
            "calmar": float(calmar_from_path(path.values)),
            "max_drawdown": float((1 - path / path.cummax()).max()),
            "net_pnl": float(path.iloc[-1] - 1.0),
            "realized_beta": _beta(net, panel),
            "days": int(len(net)), "note": note}
    if turnover is not None:
        card["turnover_mean"] = float(turnover.reindex(net.index).mean())
    return card


def _tz_card(daily: pd.DataFrame, panel: pd.DataFrame, note: str = "") -> dict:
    ruonia = _ruonia_series(panel)
    card = tz_metrics(daily, ruonia_daily=ruonia)
    card["note"] = note
    if "long_mv" in daily.columns:
        eq = daily["equity"]
        card["gross_frac_mean"] = float(((daily["long_mv"] + daily["short_mv"]) / eq).mean())
        card["turnover_ann"] = float((daily["traded_notional"] / eq).mean() * 252)
    return card


# --------------------------------------------------------------------------- ls-ladder

def ls_ladder(exp: int) -> dict | None:
    champ = _load_champion(exp)
    if champ is None:
        print(f"exp_{exp}: no champion/test_metrics.json — ls-ladder skipped")
        return None
    out: dict = {"protocol": EVAL_PROTOCOL.fingerprint(), "book_stored": champ["book"],
                 "library": list(champ["code_by_id"]), "spans": {}}

    spans = [("research", "train_val", SIM_START, "ls_diagnostic_research", "research_close")]
    require_unlocked(exp)  # post-hoc read: pipeline must have opened 2024+ first
    os.environ["ALPHA_PARTITION"] = "test"
    spans.append(("holdout", "test", TEST_START, "ls_diagnostic_holdout", "holdout_close"))

    for span, part, start, stored_ls_key, stored_book_key in spans:
        panel = load_panel(part, include_warmup=(part == "test"))
        comp = _composite(champ, panel)
        rungs: dict = {}

        bt0 = run_long_short(comp, panel)                       # resid + continuous + 3bps
        rungs["L0_resid_continuous"] = _net_card(
            bt0.net_returns, panel, start, turnover=bt0.turnover,
            note="reproduction of the stored idealized LS diagnostic")
        bt1 = run_long_short(comp, panel, basis="raw")
        rungs["L1_raw_continuous"] = _net_card(
            bt1.net_returns, panel, start, turnover=bt1.turnover,
            note="L0 -> raw returns: removes the residual (beta-stripped) attribution")
        bt2 = run_long_short(comp, panel, basis="raw", weighting="topk")
        rungs["L2_raw_topk"] = _net_card(
            bt2.net_returns, panel, start, turnover=bt2.turnover,
            note="L1 -> equal-weight top/bottom 20% book")

        net3 = fr.apply_frictions(bt2.net_returns, bt2.weights, panel)
        card3 = _net_card(net3, panel, start, turnover=bt2.turnover,
                          note="L2 + spread-only carry + 0.13*div short penalty: "
                               "overlay-alpha view (benchmark 0)")
        net3p = fr.apply_frictions(bt2.net_returns, bt2.weights, panel,
                                   rebate_proceeds=False)
        card3["sharpe_vs_cash"] = _net_card(net3p, panel, start)["sharpe"]
        rungs["L3_raw_topk_frictions"] = card3

        net3s = fr.apply_frictions(bt1.net_returns, bt1.weights, panel)
        card3s = _net_card(net3s, panel, start, turnover=bt1.turnover,
                           note="HEADLINE: target book, honest frictions. sharpe = "
                                "overlay alpha (benchmark 0); sharpe_vs_cash = full "
                                "r+spread on short gross, the excess-over-RUONIA "
                                "convention the ТЗ book is scored on")
        net3sp = fr.apply_frictions(bt1.net_returns, bt1.weights, panel,
                                    rebate_proceeds=False)
        card3s["sharpe_vs_cash"] = _net_card(net3sp, panel, start)["sharpe"]
        rungs["L3s_raw_continuous_frictions"] = card3s

        daily4 = simulate_span(panel, comp, start=start,
                               params=TZParams(side="long_short", weight_scheme="signal"))
        rungs["L4_tzsim_signal_fixed"] = _tz_card(
            daily4, panel, note="real execution engine, continuous signal weights, "
                                "fixed params (integer cash, 1% step, T+1 fills)")
        daily5 = simulate_span(panel, comp, start=start,
                               params=TZParams(side="long_short", weight_scheme="topk",
                                               top_k=10))
        rungs["L5_tzsim_topk10_fixed"] = _tz_card(
            daily5, panel, note="real engine, discrete top-10 LS book, fixed params")

        stored = champ["card"].get(stored_book_key, {})
        rungs["L6_stored_walkforward"] = {
            k: stored.get(k) for k in ("calmar", "sharpe", "net_pnl", "max_drawdown",
                                       "mean_cash_frac", "days")}
        rungs["L6_stored_walkforward"]["note"] = \
            "stored tuned walk-forward card (excess-over-RUONIA Sharpe), not recomputed"
        rungs["stored_idealized_ls"] = champ["card"].get(stored_ls_key)

        order = ["L0_resid_continuous", "L1_raw_continuous", "L2_raw_topk",
                 "L3_raw_topk_frictions", "L3s_raw_continuous_frictions",
                 "L4_tzsim_signal_fixed", "L5_tzsim_topk10_fixed",
                 "L6_stored_walkforward"]
        rungs["sharpe_by_rung"] = {k: rungs[k].get("sharpe") for k in order}
        out["spans"][span] = rungs

    stored_sh = out["spans"]["holdout"]["stored_idealized_ls"]["sharpe"]
    repro_sh = out["spans"]["holdout"]["L0_resid_continuous"]["sharpe"]
    out["l0_reproduction"] = {"stored": stored_sh, "recomputed": repro_sh,
                              "abs_diff": abs(stored_sh - repro_sh),
                              "ok": abs(stored_sh - repro_sh) < 1e-6}
    if not out["l0_reproduction"]["ok"]:
        print(f"WARNING: L0 does not reproduce the stored diagnostic "
              f"({repro_sh:+.4f} vs {stored_sh:+.4f}) — env drift, distrust the ladder")
    for span in out["spans"]:
        print(f"[{span}] sharpe by rung: " + "  ".join(
            f"{k.split('_')[0]}={v:+.2f}" for k, v in
            out["spans"][span]["sharpe_by_rung"].items() if v is not None))
    _write(exp, "ls_ladder.json", out)
    return out


# --------------------------------------------------------------------------- transfer

def _corr_table(df: pd.DataFrame, xcols, ycols) -> dict:
    tab = {}
    for x in xcols:
        for y in ycols:
            sub = df[[x, y]].dropna()
            if len(sub) < 10:
                continue
            rho, p = sps.spearmanr(sub[x], sub[y])
            tau, _ = sps.kendalltau(sub[x], sub[y])
            tab[f"{x}->{y}"] = {"spearman": float(rho), "p": float(p),
                                "kendall": float(tau), "n": int(len(sub))}
    return tab


def _bootstrap_ci(df: pd.DataFrame, x: str, y: str, n_boot: int = 2000,
                  seed: int = 7) -> dict | None:
    sub = df[[x, y]].dropna()
    if len(sub) < 10:
        return None
    rng = np.random.default_rng(seed)
    xv, yv = sub[x].values, sub[y].values
    rhos = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, len(sub), len(sub))
        rhos[b] = sps.spearmanr(xv[idx], yv[idx])[0]
    rho, _ = sps.spearmanr(xv, yv)
    return {"spearman": float(rho), "ci_2.5": float(np.nanpercentile(rhos, 2.5)),
            "ci_97.5": float(np.nanpercentile(rhos, 97.5)), "n": int(len(sub))}


def transfer(exp: int, *, holdout_ic: bool = True) -> dict | None:
    facs, _meta, stage2 = s3._load_factors(exp)
    if not stage2 or not stage2.get("factors"):
        print(f"exp_{exp}: no stage2_report.json — transfer skipped")
        return None
    s2f = stage2["factors"]
    admitted = [f for f in stage2.get("admitted", []) if f in facs]
    dup = {k: v["dup_of"] for k, v in stage2.get("structural_duplicates", {}).items()}
    dup.update(stage2.get("value_duplicates", {}))

    def keeper(fid: str) -> str | None:
        seen: set = set()
        while fid not in s2f and fid in dup and fid not in seen:
            seen.add(fid)
            fid = dup[fid]
        return fid if fid in s2f else None

    rows = []
    for fid, f in facs.items():
        kid = keeper(fid)
        if kid is None:
            continue
        r: dict = {"id": fid, "keeper": kid, "is_clone": fid != kid,
                   "admissible": bool(s2f[kid].get("admissible")),
                   "admitted": kid in admitted}
        for k in FIT_KEYS:
            v = f["metrics"].get(k)
            r[f"fit_{k}"] = float(v) if isinstance(v, (int, float)) else np.nan
        for k in V1_KEYS:
            v = s2f[kid].get(k)
            r[f"v1_{k}"] = float(v) if isinstance(v, (int, float)) else np.nan
        rows.append(r)
    df = pd.DataFrame(rows)
    uniq = df[~df["is_clone"]].copy()
    print(f"transfer sample: {len(df)} factors incl. clones, {len(uniq)} unique "
          f"(stage2 records: {len(s2f)}), admitted {len(admitted)}")

    xcols = [f"fit_{k}" for k in FIT_KEYS]
    ycols = [f"v1_{k}" for k in V1_KEYS]
    out: dict = {
        "n_all": int(len(df)), "n_unique": int(len(uniq)), "admitted": admitted,
        "corr_unique": _corr_table(uniq, xcols, ycols),
        "corr_all": _corr_table(df, xcols, ycols),
        "bootstrap_unique": {f"{x}->{y}": _bootstrap_ci(uniq, x, y)
                             for x, y in FOCUS_PAIRS},
        "note_truncation": ("the archive is already validity/fitness-truncated "
                            "(246 elites of 2256 programs); a ~0 Spearman here "
                            "means transfer is dead even among survivors"),
    }

    # decile table: fit-fitness deciles -> V1 outcomes
    dec = uniq.dropna(subset=["fit_fitness"]).copy()
    dec["decile"] = pd.qcut(dec["fit_fitness"].rank(method="first"), 10,
                            labels=list(range(1, 11)))
    out["fitness_deciles"] = dec.groupby("decile", observed=True).agg(
        fit_fitness_mean=("fit_fitness", "mean"),
        v1_calmar_mean=("v1_calmar_val", "mean"),
        v1_calmar_median=("v1_calmar_val", "median"),
        v1_rank_ic_mean=("v1_rank_ic_val", "mean"),
        v1_rank_icir_mean=("v1_rank_icir_val", "mean"),
        n=("id", "size")).reset_index().to_dict("records")

    # fresh V2 (2023) RankIC per stage2 record + V1 recomputation check
    val_panel = load_panel("val", include_warmup=True)
    ret_val = val_panel["ret"].unstack("secid")
    target = residualize_returns(ret_val, market_return(val_panel),
                                 window_bars=EVAL_PROTOCOL.beta_window_bars) \
        if market_clean_enabled() else ret_val
    # Диагностический сплит окна допуска пополам. Раньше здесь стояли V1 и V2, половины
    # под гейты и под гонку комбайнера; гонка убрана (П-21), окно допуска одно, поэтому
    # для сравнения «первая половина против второй» окно делится по числу баров. Ключи
    # v1_*/v2_* в записях сохранены, чтобы старые отчёты читались.
    gate_dates = ret_val.index[(ret_val.index >= VAL_START) & (ret_val.index <= VAL_END)]
    half = len(gate_dates) // 2
    v1_dates, v2_dates = gate_dates[:half], gate_dates[half:]
    fwd_v1 = target.loc[v1_dates].shift(-SKIP)
    fwd_v2 = target.loc[v2_dates].shift(-SKIP)

    v2_rows, v1_check_diffs, errors = [], [], []
    for kid in s2f:
        if kid not in facs:
            continue
        try:
            F = s3._factor_wide(facs[kid]["code"], val_panel) \
                .reindex(columns=ret_val.columns)
            F1, F2 = F.reindex(v1_dates), F.reindex(v2_dates)
            ic1 = ic_series(F1, fwd_v1, method="spearman")
            rec = {"id": kid,
                   "rank_ic_v1_re": float(ic1.mean()) if len(ic1) else np.nan,
                   "rank_icir_v1_re": float(icir(F1, fwd_v1, method="spearman")),
                   "rank_ic_v2": float(ic_series(F2, fwd_v2, method="spearman").mean()),
                   "rank_icir_v2": float(icir(F2, fwd_v2, method="spearman"))}
            stored_v1 = s2f[kid].get("rank_ic_val")
            if isinstance(stored_v1, (int, float)):
                v1_check_diffs.append(abs(rec["rank_ic_v1_re"] - float(stored_v1)))
            v2_rows.append(rec)
        except Exception as exc:  # noqa: BLE001 - archived code is untrusted
            errors.append({"id": kid, "error": repr(exc)[:120]})
    v2df = pd.DataFrame(v2_rows).set_index("id")
    out["v1_recompute_check"] = {"n": len(v1_check_diffs),
                                 "max_abs_diff": float(np.max(v1_check_diffs))
                                 if v1_check_diffs else None}
    out["errors"] = errors

    j = uniq.set_index("keeper").join(v2df, how="inner").reset_index()
    out["corr_v1_to_v2"] = _corr_table(
        j, ["v1_rank_ic_val", "v1_rank_icir_val", "v1_calmar_val"],
        ["rank_ic_v2", "rank_icir_v2"])
    out["v2_summary"] = {
        "rank_ic_v2_mean_all": float(v2df["rank_ic_v2"].mean()),
        "rank_ic_v2_mean_admitted": float(v2df.reindex(admitted)["rank_ic_v2"].mean()),
        "rank_icir_v2_mean_admitted": float(v2df.reindex(admitted)["rank_icir_v2"].mean()),
    }

    # holdout RankIC — admitted + composite ONLY (already burned by the champion run)
    champ = _load_champion(exp)
    if holdout_ic and champ is not None and admitted:
        ids_for_holdout = list(admitted)
        assert set(ids_for_holdout) <= set(admitted), "holdout exposure guard"
        require_unlocked(exp)  # post-hoc read: pipeline must have opened 2024+ first
        os.environ["ALPHA_PARTITION"] = "test"
        test_panel = load_panel("test", include_warmup=True)
        ret_te = test_panel["ret"].unstack("secid")
        target_te = residualize_returns(ret_te, market_return(test_panel),
                                        window_bars=EVAL_PROTOCOL.beta_window_bars) \
            if market_clean_enabled() else ret_te
        te_dates = ret_te.index[ret_te.index >= TEST_START]
        fwd_te = target_te.loc[te_dates].shift(-SKIP)
        hold = {}
        for fid in ids_for_holdout:
            F = s3._factor_wide(facs[fid]["code"], test_panel) \
                .reindex(columns=ret_te.columns).reindex(te_dates)
            hold[fid] = {"rank_ic_test": float(ic_series(F, fwd_te).mean()),
                         "rank_icir_test": float(icir(F, fwd_te, method="spearman")),
                         "rank_ic_v1": s2f[fid].get("rank_ic_val"),
                         "rank_ic_v2": (float(v2df.loc[fid, "rank_ic_v2"])
                                        if fid in v2df.index else None)}
        comp_te = _composite(champ, test_panel) \
            .reindex(columns=ret_te.columns).reindex(te_dates)
        hold["composite"] = {"rank_ic_test": float(ic_series(comp_te, fwd_te).mean()),
                             "rank_icir_test": float(icir(comp_te, fwd_te,
                                                          method="spearman"))}
        out["holdout_ic"] = hold
        out["holdout_ic_note"] = ("post-mortem forensics for already-burned ids; "
                                  "must not feed any future selection")

    out["per_factor"] = json.loads(
        uniq.set_index("keeper").join(v2df, how="left").reset_index()
        .to_json(orient="records"))
    _write(exp, "transfer.json", out)
    for pair, ci in out["bootstrap_unique"].items():
        if ci:
            print(f"  {pair}: rho={ci['spearman']:+.3f} "
                  f"[{ci['ci_2.5']:+.3f}, {ci['ci_97.5']:+.3f}]")
    return out


# --------------------------------------------------------------------------- champion

def champion(exp: int) -> dict | None:
    champ = _load_champion(exp)
    if champ is None:
        print(f"exp_{exp}: no champion — decomposition skipped")
        return None
    ref_path = _exp_dir(exp) / "champion" / "daily_holdout[close].csv"
    if not ref_path.exists():
        print(f"exp_{exp}: no daily_holdout[close].csv — decomposition skipped")
        return None
    require_unlocked(exp)  # post-hoc read: pipeline must have opened 2024+ first
    os.environ["ALPHA_PARTITION"] = "test"
    os.environ["ALPHA_BOOK"] = champ["book"]
    os.environ.pop("ALPHA_WEIGHTS", None)          # exp_9 champion ran the topk scheme
    from foundation.tz_walkforward import FULL_GRID
    test_panel = load_panel("test", include_warmup=True)
    comp = _composite(champ, test_panel)
    wf = run_walkforward(test_panel, comp, sim_start=TEST_START, grid=FULL_GRID,
                         price_basis="close")
    d = wf.daily
    ref = pd.read_csv(ref_path, index_col=0, parse_dates=True)
    aligned = d["equity"].reindex(ref.index)
    max_abs = float((aligned - ref["equity"]).abs().max())
    reproduced = bool(np.array_equal(aligned.values, ref["equity"].values))
    print(f"equity reproduction: bit-for-bit={reproduced}, max_abs_diff={max_abs:.3g} RUB")
    if not reproduced and max_abs > 1.0:   # > 1 RUB on a 1e9 book = env drift
        print("WARNING: champion rerun deviates from the stored path; "
              "decomposition reflects the RERUN, not the stored card")

    # cash identity: Δcash = ruonia + div_long + div_short − borrow + trade_cash
    cash = d["cash_frac"] * d["equity"]
    resid = (cash.diff()
             - d["ruonia_pnl"] - d["div_long"] - d["div_short"]
             + d["borrow_cost"] - d["trade_cash"]).iloc[1:]
    cash_identity_max = float(resid.abs().max())

    comp_cols = ["ruonia_pnl", "div_long", "div_short", "borrow_cost", "fee"]
    eq_prev = d["equity"].shift(1)
    frac = d[comp_cols].div(eq_prev, axis=0)
    frac[["borrow_cost", "fee"]] *= -1.0          # costs enter the sum with a minus
    price_pnl = (d["equity"].diff() - d["ruonia_pnl"] - d["div_long"] - d["div_short"]
                 + d["borrow_cost"] + d["fee"])
    frac["price_pnl"] = price_pnl / eq_prev
    ann = {c: float(frac[c].mean() * 252) for c in frac.columns}
    yearly = frac.groupby(frac.index.year).sum()

    out = {
        "reproduced_bit_for_bit": reproduced, "equity_max_abs_diff_rub": max_abs,
        "cash_identity_max_abs_rub": cash_identity_max,
        "annualized_contribution_frac": ann,
        "yearly_contribution_frac": json.loads(yearly.to_json(orient="index")),
        "gross_frac_mean": float(((d["long_mv"] + d["short_mv"]) / d["equity"]).mean()),
        "long_mv_frac_mean": float((d["long_mv"] / d["equity"]).mean()),
        "short_mv_frac_mean": float((d["short_mv"] / d["equity"]).mean()),
        "n_long_mean": float(d["n_long"].mean()), "n_short_mean": float(d["n_short"].mean()),
        "turnover_ann": float((d["traded_notional"] / d["equity"]).mean() * 252),
        "fees_total_rub": float(d["fee"].sum()),
        "top_k_schedule_counts": wf.schedule["top_k"].value_counts().to_dict(),
        "stored_fee_sweep": {k: champ["card"].get(k) for k in
                             ("holdout_close", "holdout_close_10bps",
                              "holdout_close_30bps")},
        "stored_capacity": champ["card"].get("holdout_close", {}).get("capacity"),
        "note_cash_frac": ("~99% cash is partly mechanical for an LS book: short-sale "
                           "proceeds sit in cash (cash ≈ equity + short_mv − long_mv); "
                           "judge exposure by gross_frac, not cash_frac"),
    }
    d.to_csv(_out_dir(exp) / "champion_daily_instrumented.csv")
    _write(exp, "champion_decomp.json", out)
    print("annualized contributions (frac of equity): " +
          "  ".join(f"{k}={v:+.3%}" for k, v in ann.items()))
    return out


# ------------------------------------------------------------------------- sensitivity

def sensitivity(exp: int) -> dict | None:
    champ = _load_champion(exp)
    if champ is None:
        print(f"exp_{exp}: no champion — sensitivity skipped")
        return None
    out: dict = {"configs": {}, "note": (
        "holdout reruns widen exposure for the ALREADY-BURNED composite only; results "
        "steer process repair — any repaired config must re-qualify on V1/V2 before a "
        "future holdout look")}
    require_unlocked(exp)  # post-hoc read: pipeline must have opened 2024+ first
    os.environ["ALPHA_PARTITION"] = "test"
    for span, part, start in (("holdout", "test", TEST_START),
                              ("research", "train_val", SIM_START)):
        panel = load_panel(part, include_warmup=(part == "test"))
        comp = _composite(champ, panel)
        # target signal-LS book: EMA smoothing of the composite x trade threshold
        for smooth in (0, 5, 10):
            comp_s = comp if smooth == 0 else comp.ewm(span=smooth, min_periods=1).mean()
            for th in (0.01, 0.02):
                p = TZParams(side="long_short", weight_scheme="signal", threshold=th)
                daily = simulate_span(panel, comp_s, params=p, start=start)
                key = f"{span}_signalLS_ema{smooth}_th{int(th * 100)}pct"
                out["configs"][key] = _tz_card(daily, panel,
                                               note="EMA smoothing approximates weight "
                                                    "smoothing (rank inertia)")
                c = out["configs"][key]
                print(f"  {key:44s} sharpe={c['sharpe']:+.2f} calmar={c['calmar']:+.2f} "
                      f"pnl={c['net_pnl']:+.1%} turn={c.get('turnover_ann', float('nan')):.1f}x")
        # small-K reference books, fixed params
        for k in (3, 5, 10):
            for side in ("long", "long_short"):
                p = TZParams(side=side, weight_scheme="topk", top_k=k)
                daily = simulate_span(panel, comp, params=p, start=start)
                key = f"{span}_top{k}_{side}"
                out["configs"][key] = _tz_card(daily, panel)
                c = out["configs"][key]
                print(f"  {key:44s} sharpe={c['sharpe']:+.2f} calmar={c['calmar']:+.2f} "
                      f"pnl={c['net_pnl']:+.1%}")
    _write(exp, "sensitivity.json", out)
    return out


# ------------------------------------------------------------------------------ report

def _fmt(v, spec: str = "+.2f") -> str:
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "n/a"
    return format(v, spec)


def report(exp: int) -> None:
    od = _out_dir(exp)
    blobs = {}
    for name in ("ls_ladder", "transfer", "champion_decomp", "sensitivity"):
        p = od / f"{name}.json"
        blobs[name] = json.loads(p.read_text()) if p.exists() else None

    lines = [f"# Diagnostic report — exp_{exp}", ""]
    ladder = blobs["ls_ladder"]
    verdict = "UNKNOWN"
    if ladder:
        h = ladder["spans"]["holdout"]
        overlay = h["L3s_raw_continuous_frictions"]["sharpe"]
        vs_cash = h["L3s_raw_continuous_frictions"].get("sharpe_vs_cash")
        alive = overlay > 1.0
        clears_cash = vs_cash is not None and vs_cash > 0.5
        if alive and clears_cash:
            verdict = ("SIGNAL ALIVE AND MONETIZABLE — the book beats deposits net of "
                       "everything; scale it and keep the factor set")
        elif alive:
            verdict = ("SIGNAL ALIVE, BOOK BELOW THE CASH HURDLE — the cross-sectional "
                       "alpha survives honest frictions on 2024+ (overlay Sharpe "
                       f"{_fmt(overlay)}), but at the current rate regime a gross-1x "
                       "dollar-neutral book cannot clear RUONIA+spread (vs-cash Sharpe "
                       f"{_fmt(vs_cash)}). Repair MONETIZATION (gross, turnover, carry-"
                       "aware selection) AND keep improving signal strength; the "
                       "selection layer still needs the RankICIR repair (see transfer)")
        elif overlay <= 0.3:
            verdict = ("SIGNAL DEAD OOS — even the honest friction-adjusted overlay "
                       "fails on 2024+; repair SELECTION (RankICIR fitness, bigger "
                       "ensemble, complexity penalty) and lower expectations")
        else:
            verdict = ("INTERMEDIATE — some alpha survives but thinly; both repair "
                       "branches apply, arbitrate with the rung deltas below")
        lines += ["## Decision tree (two axes)",
                  f"L3s holdout (continuous signal weights, raw returns, honest "
                  f"frictions): overlay-alpha **Sharpe {_fmt(overlay)}** (benchmark 0); "
                  f"vs-cash **Sharpe {_fmt(vs_cash)}** (full r+spread on short gross, "
                  f"the tz excess-over-RUONIA convention).",
                  "", f"**Verdict: {verdict}**", "",
                  f"L0 reproduction of the stored idealized diagnostic: "
                  f"{ladder['l0_reproduction']}", "",
                  "## LS ladder (each rung changes one thing)", "",
                  "| rung | holdout Sharpe | research Sharpe | note |",
                  "|---|---|---|---|"]
        r = ladder["spans"]["research"]
        for k in h["sharpe_by_rung"]:
            lines.append(f"| {k} | {_fmt(h[k].get('sharpe'))} | "
                         f"{_fmt(r[k].get('sharpe'))} | {h[k].get('note', '')} |")
        lines.append("")
    tr = blobs["transfer"]
    if tr:
        lines += ["## Fitness -> selection transfer (Spearman, unique factors)", "",
                  "| pair | rho | 95% CI | n |", "|---|---|---|---|"]
        for pair, ci in (tr.get("bootstrap_unique") or {}).items():
            if ci:
                lines.append(f"| {pair} | {_fmt(ci['spearman'], '+.3f')} | "
                             f"[{_fmt(ci['ci_2.5'], '+.3f')}, "
                             f"{_fmt(ci['ci_97.5'], '+.3f')}] | {ci['n']} |")
        lines += ["", f"V1 recompute check: {tr.get('v1_recompute_check')}",
                  f"V2 summary: {tr.get('v2_summary')}", "",
                  "### Adjacent-window transfer V1 (2020-22) -> V2 (2023)", "",
                  "| pair | rho | n |", "|---|---|---|"]
        for pair, c in (tr.get("corr_v1_to_v2") or {}).items():
            lines.append(f"| {pair} | {_fmt(c['spearman'], '+.3f')} | {c['n']} |")
        lines += ["",
                  "Implication: rank-IC metrics DO transfer between adjacent windows "
                  "(rho ~0.7) while NOTHING measured on the 2014-2019 fit span predicts "
                  "V1 (table above). The evolution is blind not because of the metric "
                  "alone but because of the span it is scored on (4-32 names, another "
                  "rate/market regime). A RankICIR fitness must be computed on recent "
                  "data (rolling or recency-weighted) to give the search any signal.", ""]
        if tr.get("holdout_ic"):
            lines += ["### Holdout RankIC (admitted + composite, burned ids only)", "",
                      "| id | v1 | v2 | test |", "|---|---|---|---|"]
            for fid, rec in tr["holdout_ic"].items():
                lines.append(
                    f"| {fid[:8]} | {_fmt(rec.get('rank_ic_v1'), '+.4f')} | "
                    f"{_fmt(rec.get('rank_ic_v2'), '+.4f')} | "
                    f"{_fmt(rec.get('rank_ic_test'), '+.4f')} |")
            lines.append("")
    ch = blobs["champion_decomp"]
    if ch:
        lines += ["## Champion holdout PnL decomposition (instrumented rerun)", "",
                  f"Reproduced bit-for-bit: {ch['reproduced_bit_for_bit']} "
                  f"(max |Δequity| {ch['equity_max_abs_diff_rub']:.3g} RUB; cash identity "
                  f"residual {ch['cash_identity_max_abs_rub']:.3g} RUB)", "",
                  "Annualized contributions (fraction of equity):", ""]
        for k, v in ch["annualized_contribution_frac"].items():
            lines.append(f"- {k}: {_fmt(v, '+.2%')}")
        lines += ["",
                  f"Gross exposure mean {_fmt(ch['gross_frac_mean'], '.2f')} "
                  f"(long {_fmt(ch['long_mv_frac_mean'], '.2f')} / short "
                  f"{_fmt(ch['short_mv_frac_mean'], '.2f')}); annual turnover "
                  f"{_fmt(ch['turnover_ann'], '.1f')}x; top_k schedule "
                  f"{ch['top_k_schedule_counts']}",
                  f"{ch['note_cash_frac']}", ""]
    se = blobs["sensitivity"]
    if se:
        lines += ["## Sensitivities (fixed-parameter reruns of the composite)", "",
                  "| config | Sharpe | Calmar | PnL | turnover |", "|---|---|---|---|---|"]
        for key, c in se["configs"].items():
            lines.append(f"| {key} | {_fmt(c['sharpe'])} | {_fmt(c['calmar'])} | "
                         f"{_fmt(c['net_pnl'], '+.1%')} | "
                         f"{_fmt(c.get('turnover_ann'), '.1f')} |")
        lines += ["", se["note"], ""]
    lines += ["## Provenance",
              f"- protocol: {EVAL_PROTOCOL.fingerprint()}",
              "- stored numbers come from champion/test_metrics.json; recomputed numbers "
              "from this diagnostics run (see the JSON files next to this report)",
              "- holdout exposure limited to the admitted ids + composite (already "
              "burned); nothing here may feed a future selection", ""]
    (od / "diagnostic_report.md").write_text("\n".join(lines))
    print(f"wrote {od / 'diagnostic_report.md'}")
    print(f"VERDICT: {verdict}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("cmd", choices=["transfer", "ls-ladder", "champion", "sensitivity",
                                    "report", "all"])
    ap.add_argument("--no-holdout-ic", action="store_true",
                    help="skip holdout RankIC even for the burned admitted ids")
    args = ap.parse_args()
    if args.cmd in ("transfer", "all"):
        transfer(args.exp, holdout_ic=not args.no_holdout_ic)
    if args.cmd in ("ls-ladder", "all"):
        ls_ladder(args.exp)
    if args.cmd in ("champion", "all"):
        champion(args.exp)
    if args.cmd in ("sensitivity", "all"):
        sensitivity(args.exp)
    if args.cmd in ("report", "all"):
        report(args.exp)


if __name__ == "__main__":
    main()
