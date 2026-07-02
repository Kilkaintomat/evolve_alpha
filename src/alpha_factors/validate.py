"""Validator for a candidate factor program: the evolution read-out (the fitness seam).

The engine executes entrypoint(panel) to obtain the factor matrix F[begin, secid], then calls
validate(panel, F). The candidate is scored through the ТЗ.txt protocol: the factor ranks the
top-K book with a RUONIA cash leg (tz_sim; ALPHA_BOOK=long — п.10 'лонги', default — or
long_short — п.10 'шорты': bottom-K sold short, dollar-neutral), driven by the 70/30/30
walk-forward with per-window val tuning (tz_walkforward), minitests reported from 2014-01-01.
The primary key is `fitness`: the walk-forward Calmar by default (ТЗ п.7 "кальмар — главная
метрика"); ALPHA_FITNESS_METRIC switches it to sharpe / rank_ic (x100) / net_pnl for
evolution-direction A/B runs. The IC family versus market-residual forward returns stays as
diagnostics and feeds the MAP axes (ic_decay_horizon, factor_autocorr); complexity_score is
merged in by the engine. Never raises: on any failure it returns sentinels so the candidate
is recorded as invalid.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from foundation.eval_protocol import EVAL_PROTOCOL
from foundation.market_series import market_return, market_clean_enabled
from foundation.splits import SIM_START
from foundation.tz_walkforward import run_walkforward
from factor_research.ic_metrics import residualize_returns, ic_report

COVERAGE_MIN = float(os.environ.get("ALPHA_COVERAGE_MIN", "0.5"))
# Evolution direction (the launch flag). The report's base modes are Calmar/Sharpe of the
# ТЗ walk-forward book; rank_ic (the original Fig-4 mode: pure ranking skill on residual
# forward returns) and net_pnl (raw walk-forward PnL) are selectable for A/B experiments.
FITNESS_METRIC = os.environ.get("ALPHA_FITNESS_METRIC", "calmar").strip().lower()
_FITNESS_ALIASES = {"pnl": "net_pnl", "rankic": "rank_ic", "ic": "rank_ic"}
FITNESS_METRIC = _FITNESS_ALIASES.get(FITNESS_METRIC, FITNESS_METRIC)
SENTINEL = -10.0
_RATIO_KEYS = ("fitness", "sharpe", "calmar", "sortino", "rank_ic", "ic", "icir", "rank_icir")
_MISSING = object()


def _sentinels() -> dict[str, float]:
    out = {k: SENTINEL for k in _RATIO_KEYS}
    out.update({
        "mdd": 1.0, "net_pnl": -1.0, "ic_tstat": 0.0, "pos_ic_bars": 0.0,
        "quantile_spread": 0.0, "coverage": 0.0, "ic_decay_horizon": 1.0,
        "factor_autocorr": 0.0, "is_valid": 0.0,
    })
    return out


def _to_wide(result) -> pd.DataFrame:
    if isinstance(result, pd.DataFrame):
        return result.iloc[:, 0].unstack("secid") if isinstance(result.index, pd.MultiIndex) else result
    if isinstance(result, pd.Series) and isinstance(result.index, pd.MultiIndex):
        return result.unstack("secid")
    raise ValueError("factor must return a wide (begin x secid) frame or a (begin, secid) Series")


def _sortino(net: np.ndarray, annual_days: int = 252) -> float:
    r = net[np.isfinite(net)]
    if r.size < 2:
        return SENTINEL
    downside = r[r < 0]
    ds = float(downside.std()) if downside.size else 0.0
    return float(r.mean() / ds * np.sqrt(annual_days)) if ds > 1e-12 else SENTINEL


def validate(context, result=_MISSING) -> dict[str, float]:
    """Score one candidate factor. Accepts validate(panel, F) or validate(F) (loads the panel)."""
    try:
        if result is _MISSING:  # non-contextual fallback: only the factor was passed
            result = context
            from foundation.panel_loader import load_panel
            context = load_panel(os.environ.get("ALPHA_FITNESS_PARTITION", "train"),  # type: ignore[arg-type]
                                 include_warmup=True)

        panel = context
        ret_wide = panel["ret"].unstack("secid")
        factor = _to_wide(result).astype(float).reindex(columns=ret_wide.columns)

        clean = market_clean_enabled()
        if clean:
            target = residualize_returns(ret_wide, market_return(panel),
                                         window_bars=EVAL_PROTOCOL.beta_window_bars)
        else:
            target = ret_wide  # noresid mode: IC diagnostics on raw returns

        listed = ret_wide.notna()
        cov = (factor.notna() & listed).sum(axis=1) / listed.sum(axis=1).replace(0, np.nan)
        coverage = float(cov.dropna().mean()) if cov.notna().any() else 0.0

        # Scheme step 4 before step 5: cheap read-outs first, the expensive walk-forward
        # only for candidates that cover the universe at all.
        if coverage < COVERAGE_MIN:
            out = _sentinels()
            out["coverage"] = coverage
            return out

        rep = ic_report(factor, target)

        # ТЗ protocol: long-only top-K book with RUONIA cash, 70/30/30 walk-forward with
        # per-window val tuning, minitests reported from SIM_START (2014-01-01).
        wf = run_walkforward(panel, factor, sim_start=SIM_START)
        m = wf.metrics
        sharpe = float(m["sharpe"])
        calmar = float(m["calmar"])
        net = wf.daily["ret"].fillna(0.0)
        # ТЗ п.7 metric card, computed inside the evolution loop for every candidate:
        # PnL (net_pnl), Sharpe over RUONIA, Calmar (primary by default), MDD, Sortino.
        sortino = float(m.get("sortino", float("nan")))
        if not np.isfinite(sortino):
            sortino = _sortino(net.values)
        out = {
            "sharpe": sharpe,
            "calmar": calmar,
            "mdd": float(m["max_drawdown"]),
            "net_pnl": float(m["net_pnl"]),
            "sortino": sortino,
            "rank_ic": float(rep["rank_ic"]),
            "ic": float(rep["ic"]),
            "icir": float(rep["icir"]),
            "rank_icir": float(rep["rank_icir"]),
            "ic_tstat": float(rep["ic_tstat"]),
            "pos_ic_bars": float(rep["pos_ic_bars"]),
            "quantile_spread": float(rep["quantile_spread"]),
            "coverage": coverage,
            "ic_decay_horizon": float(rep["ic_decay_horizon"]),
            "factor_autocorr": float(rep["factor_autocorr"]),
        }
        # fitness = the metric named by ALPHA_FITNESS_METRIC (calmar default; sharpe,
        # rank_ic and net_pnl selectable for A/B evolution-direction experiments).
        # rank_ic is scaled x100 (units: RankIC percentage points): raw daily RankICs live
        # in 0.01-0.04 — a near-flat fitness landscape whose deltas also sat below the
        # PROMPT-side significant_change=0.05 marker (metrics.yaml; the engine's archive
        # acceptance uses a strict > and never reads it). The first exp_4 attempt starved
        # on that flat landscape (8750 orphaned mutations by generation 5) before scaling.
        out["fitness"] = float(out.get(FITNESS_METRIC, calmar))
        if FITNESS_METRIC == "rank_ic":
            out["fitness"] *= 100.0

        # Lenient archive-validity: the candidate ran, covers enough names, and trades a live
        # book. The statistical admission gates (t-stat, ICIR, ADF, DSR, PBO) are Stage 2.
        runnable = (coverage >= COVERAGE_MIN and calmar > SENTINEL + 1e-6
                    and float(net.std()) > 0 and out["rank_ic"] == out["rank_ic"])
        out["is_valid"] = 1.0 if runnable else 0.0

        for k, v in out.items():
            if v is None or (isinstance(v, float) and not np.isfinite(v)):
                out[k] = SENTINEL if k in _RATIO_KEYS else 0.0
        return out
    except Exception:
        return _sentinels()
