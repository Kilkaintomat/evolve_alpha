"""Stage-2 V1 book layer switch: tz walk-forward (default) or top-k/drop-1 book.

Stat-tests audit 2026-07-17 (docs/stat_tests_audit_2026-07-17.md, verdict 7 +
action items 1-2, 4): stage-2 DSR/PBO/correlation clusters were computed on the
legacy tz walk-forward book (RUONIA cash parking; its top_k is fixed at 10 since
2026-07-28, same size as here) even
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

Per-test-window results (2026-07-28): the top-k book reports ``blocks`` and the
two aggregates ``block_pos_frac`` / ``worst_block_mdd`` over the span it is run
on, so the stage-2 stability gate (pool.block_consistency_gate) can judge either
book layer. Window geometry comes from the same three variables the tz book
reads (ALPHA_WF_LOOKBACK / ALPHA_WF_TEST / ALPHA_WF_STEP, via the module
attributes of foundation.tz_walkforward), and each window is rebased at its own
first bar exactly as run_walkforward does, so the two numbers mean the same
thing in both books. On the production gate span (ALPHA_GATE_START=2022-01-01,
ALPHA_GATE_END=2023-12-31: 506 trading days 2022-01-03..2023-12-29) the defaults
give 17 windows, 16 of 30 bars and a trailing one of 26.

One asymmetry with the tz book: the top-k book has no tunable strategy layer
(k / n_drop / fee are fixed by ALPHA_TK_TOPK / ALPHA_TK_NDROP / ALPHA_TK_FEE_BPS
and constant across windows), so the lookback sets only how much history must
precede the first window. There is no per-window parameter argmax to mirror.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

import foundation.tz_walkforward as tzwf
from factor_portfolio.topk_sim import simulate_topk_dropout

_STAGE2_BOOKS = ("tz", "topk")

# Book layers that produce block_pos_frac / worst_block_mdd. Kept separate from
# _STAGE2_BOOKS on purpose: a book layer added later is absent from this tuple
# until someone teaches it to emit the two fields, so run_stage2's capability
# check (require_block_metric_book) exits loudly instead of gating on missing
# values.
BOOKS_WITH_BLOCK_METRICS = ("tz", "topk")


def book_emits_block_metrics(book: str) -> bool:
    """True when book layer ``book`` reports block_pos_frac / worst_block_mdd."""
    return book in BOOKS_WITH_BLOCK_METRICS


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


def equity_blocks(equity: pd.Series, *, minitest: int, step: int,
                  first: int = 0) -> list[dict]:
    """Split a continuous equity path into test windows: {start, end, net_pnl, mdd}.

    Mirrors the block construction of tz_walkforward.run_walkforward (its window
    loop and the block dict it appends per minitest segment): cut each window at
    min(i + minitest, len(equity)), advance by ``step``, emit the trailing partial
    window as a block too. Every window is rebased at its OWN first bar, so
    net_pnl = last/first - 1 excludes that first bar's own return and mdd is the
    deepest drawdown inside the window, not inside the stitched curve.

    ``first`` is the index of the bar the window loop starts from: the top-k
    counterpart of the tz driver's t0 clamp, see topk_v1_book.

    A window whose first equity value is not finite or is <= 0 is skipped: the
    simulators cannot produce that on a live book, and a zero divisor would
    poison both aggregates.
    """
    if minitest < 1 or step < 1:
        raise ValueError(f"minitest and step must be >= 1, got {minitest} / {step}")
    values = np.asarray(equity.to_numpy(), dtype=float)
    n = len(values)
    blocks: list[dict] = []
    i = max(int(first), 0)
    while i < n:
        stop = min(i + minitest, n)
        base = values[i]
        if np.isfinite(base) and base > 0.0:
            path = values[i:stop] / base
            peak = np.maximum.accumulate(path)
            blocks.append({
                "start": equity.index[i],
                "end": equity.index[stop - 1],
                "net_pnl": float(path[-1] - 1.0),
                "mdd": float((1.0 - path / peak).max()),
            })
        i += step
    return blocks


def block_metrics(blocks: list[dict]) -> dict:
    """The two aggregates the stability gate reads, with tz's definitions.

    block_pos_frac = share of windows that end net positive, worst_block_mdd =
    the deepest single-window drawdown. Both fall back to 0.0 on an empty block
    list, the same fallback run_walkforward applies. That fallback is a
    rejection: 0.0 < ALPHA_BLOCK_POS_MIN (0.55), so pool.block_consistency_gate
    turns an unsplittable span into a failed candidate instead of a passed one.
    """
    if not blocks:
        return {"block_pos_frac": 0.0, "worst_block_mdd": 0.0}
    return {"block_pos_frac": float(np.mean([b["net_pnl"] > 0 for b in blocks])),
            "worst_block_mdd": float(max(b["mdd"] for b in blocks))}


@dataclass
class TopkBookResult:
    """Duck-type stand-in for tz_walkforward.WalkForwardResult in stage-2.

    ``daily`` carries the columns selection_series needs (ret, cash_frac);
    ``metrics`` is the top-k metric card (sharpe/calmar/sortino/max_drawdown/
    net_pnl/cagr/martin/ulcer/...), replacing wf.metrics in the *_val report
    fields so admission diagnostics and the book series describe the SAME book.
    ``blocks`` mirrors tz_walkforward.WalkForwardResult.blocks field for field
    (start, end, net_pnl, mdd per test window), so stage 2 receives the same
    structure whichever book layer produced it.
    """
    daily: pd.DataFrame
    metrics: dict
    blocks: list[dict] = field(default_factory=list)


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
    equity: pd.Series = card["equity"]  # type: ignore[assignment]
    daily = pd.DataFrame({"ret": net, "cash_frac": 0.0}, index=net.index)
    metrics = {key: val for key, val in card.items() if key not in ("net", "equity")}
    # Per-test-window split of the book's own equity path. Geometry comes from the
    # tz module attributes so ALPHA_WF_TEST / ALPHA_WF_STEP drive both books through
    # one reader. No warmup clamp (first=0): the tz driver skips its first
    # MINI_TRAIN + VAL_LEN bars because its per-window tuner needs them, and the
    # top-k book has no tunable layer, so clamping here would drop 100 of the 506
    # gate-span bars for nothing.
    blocks = equity_blocks(equity, minitest=tzwf.MINITEST, step=tzwf.STEP)
    metrics.update(block_metrics(blocks))
    return TopkBookResult(daily=daily, metrics=metrics, blocks=blocks)
