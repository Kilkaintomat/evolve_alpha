"""Stage-2 V1 book layer switch: tz walk-forward (default) or top-k/drop-1 book.

Stat-tests audit 2026-07-17 (docs/stat_tests_audit_2026-07-17.md, verdict 7 +
action items 1-2, 4): stage-2 DSR/PBO/correlation clusters were computed on the
legacy tz walk-forward book (RUONIA cash parking, per-window top_k tuner) even
for the exp_15/16 contour whose fitness and deployment book is the one-pass
top-k/drop-1 simulator (factor_portfolio.topk_sim). Admission statistics with
absolute thresholds (DSR >= x, PBO < 0.5) should be measured on the monetization
that is actually deployed, so run_stage2.py gains an additive env switch:

    ALPHA_STAGE2_BOOK=tz    (default) — existing behaviour, byte-identical;
    ALPHA_STAGE2_BOOK=topk            — V1 candidate books from
                                        simulate_topk_dropout (k=10, n_drop=1,
                                        fee=3 bp: the live contour parameters,
                                        overridable via ALPHA_TK_* like the
                                        tk validate snapshots).

Window discipline (audit item 4): simulate_topk_dropout already applies the
T+1 lag internally (``score_wide = factor.shift(1)``), so the RAW factor matrix
is passed — adding a second shift here would double the lag. ``sim_stop`` is
implemented by truncating the panel: the simulator is forward-only, so bars up
to the cut are bit-identical to a longer run (pinned by tests).

cash_frac convention (audit item 2): the top-k book is fully invested by
construction (the only cash residue is the 3 bp buy-fee reserve on swap days),
so the daily frame carries the documented constant ``cash_frac = 0.0`` and the
long-book ``selection_series`` reduces to the exact ``ret - mkt`` identity
(audit item 8).
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import pandas as pd

from factor_portfolio.topk_sim import simulate_topk_dropout

_STAGE2_BOOKS = ("tz", "topk")


def stage2_book(mode: str | None = None) -> str:
    """Stage-2 book layer, env ALPHA_STAGE2_BOOK (default "tz").

    Read at CALL time (not import time) so drivers and tests can flip it after
    the module is imported.
    """
    mode = mode if mode is not None else os.environ.get("ALPHA_STAGE2_BOOK", "tz")
    mode = str(mode).strip().lower()
    if mode not in _STAGE2_BOOKS:
        raise ValueError(f"unknown ALPHA_STAGE2_BOOK {mode!r} (expected tz|topk)")
    return mode


@dataclass
class TopkBookResult:
    """Duck-type stand-in for tz_walkforward.WalkForwardResult in stage-2.

    ``daily`` carries the columns selection_series needs (ret, cash_frac);
    ``metrics`` is the top-k metric card (sharpe/calmar/sortino/max_drawdown/
    net_pnl/cagr/martin/ulcer/...), replacing wf.metrics in the *_val report
    fields so admission diagnostics and the book series describe the SAME book.
    """
    daily: pd.DataFrame
    metrics: dict


def topk_v1_book(factor_wide: pd.DataFrame, panel: pd.DataFrame, *,
                 sim_start: pd.Timestamp, sim_stop: pd.Timestamp | None = None,
                 k: int | None = None, n_drop: int | None = None,
                 fee: float | None = None) -> TopkBookResult:
    """Candidate V1 book on the top-k/drop-1 simulator over [sim_start, sim_stop].

    Defaults follow the live tk contour envs (ALPHA_TK_TOPK / ALPHA_TK_NDROP /
    ALPHA_TK_FEE_BPS with 10 / 1 / 3 bp), matching src/alpha_factors_tk_*/
    validate.py so the gates judge the book the fitness measured.
    """
    k = int(os.environ.get("ALPHA_TK_TOPK", "10")) if k is None else int(k)
    n_drop = int(os.environ.get("ALPHA_TK_NDROP", "1")) if n_drop is None else int(n_drop)
    fee = (float(os.environ.get("ALPHA_TK_FEE_BPS", "3")) / 10000.0
           if fee is None else float(fee))

    if sim_stop is not None:
        keep = panel.index.get_level_values("begin") <= pd.Timestamp(sim_stop)
        panel = panel.loc[keep]

    card = simulate_topk_dropout(factor_wide, panel, k=k, n_drop=n_drop,
                                 fee=fee, sim_start=sim_start)
    net: pd.Series = card["net"]  # type: ignore[assignment]
    daily = pd.DataFrame({"ret": net, "cash_frac": 0.0}, index=net.index)
    metrics = {key: val for key, val in card.items() if key not in ("net", "equity")}
    return TopkBookResult(daily=daily, metrics=metrics)
