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
from foundation.market_series import market_return, market_clean_enabled, ic_target
from foundation.splits import SIM_START
from foundation.universe import liquid_mask
# run_walkforward больше не участвует в приспособленности (П-4/П-5 отчёта об аудите):
# книга кандидата считается одним проходом simulate_topk_dropout.
# from foundation.tz_walkforward import run_walkforward
from factor_portfolio.topk_sim import simulate_topk_dropout
from factor_research.ic_metrics import residualize_returns, ic_report, ic_series, _xs_corr

COVERAGE_MIN = float(os.environ.get("ALPHA_COVERAGE_MIN", "0.5"))
# Point-in-time universe (2026-07-24 leak fix). A causal factor ABSTAINS (NaN) on a name
# it is not trading on a bar; the panel is point-in-time, so a not-yet-listed or delisted
# name has no row and unstacks to NaN. A factor that fills those structural NaNs (the
# unstack(...).fillna(0) idiom) injects a future-listed name into PAST cross-sections, so
# the rank of the live names depends on which names will list in the FUTURE — a look-ahead
# leak. We defend in three precise layers, NOT with a fitness-time hard gate on "did the
# factor touch a non-live cell": that proxy has a 98% false-positive rate (52 of 53 seeds
# it flags are prefix-replay-clean at max_abs_diff 0.0 — Alpha101 IndNeutralize / Alpha158
# COUNT fills that never move a live rank), so gating on it would discard valid mechanisms.
# The layers: (1) mask the factor to the live universe here, so the fitness itself is
# point-in-time (phantom cells are NaN before any metric); (2) a static scan rejects the
# dominant unstack(...).fillna(const) idiom at evolution time (constants.DANGEROUS_PATTERNS,
# absent from all 448 seeds); (3) the stage-2 prefix-replay is the authoritative hard gate.
# pit_fill_frac (share of non-live cells the raw factor painted) is reported, not gated.
# Evolution direction (the launch flag). The report's base modes are Calmar/Sharpe of the
# ТЗ walk-forward book; rank_ic (the original Fig-4 mode: pure ranking skill on residual
# forward returns) and net_pnl (raw walk-forward PnL) are selectable for A/B experiments.
# "ricir" (2026-07-09, exp_11 contour) scores recency-weighted RankICIR minus a turnover
# penalty: the exp_9 post-mortem showed the walk-forward Calmar on the fit span carries
# ZERO rank information about the selection window (Spearman -0.06, and the top-fitness
# decile had the WORST subsequent IC), while rank-IC metrics transfer between adjacent
# recent windows (V1->V2 rho ~0.71). See experiments/exp_9/diagnostics/.
# "martin" (2026-07-09, exp_12 contour): recency-weighted Martin ratio (ann. return /
# Ulcer index) of the honest tail-signal overlay over half-year blocks, minus a
# dispersion penalty and the turnover penalty. Pre-flight on the exp_9 archive
# (diagnostics/martin_fitness_preflight.json): fitness through 2021 -> next-2y returns
# rho +0.46 / next-2y Martin +0.44 (plain book Calmar was -0.06 on the same test).
FITNESS_METRIC = os.environ.get("ALPHA_FITNESS_METRIC", "calmar").strip().lower() or "calmar"
_FITNESS_ALIASES = {"pnl": "net_pnl", "rankic": "rank_ic", "ic": "rank_ic",
                    "rank_icir_recency": "ricir", "icir_recency": "ricir",
                    "martin_recency": "martin", "upi": "martin"}
FITNESS_METRIC = _FITNESS_ALIASES.get(FITNESS_METRIC, FITNESS_METRIC)
# tk contour (ported from alpha_factors_tk_ulcer, 2026-07-23): the one-pass long-only
# top-k/drop-n book of topk_sim (qlib TopkDropoutStrategy mechanics, no cash yield).
#   tk_martin    : Martin ratio (excess CAGR / Ulcer) of that book;
#   tk_pnl_ulcer : net_pnl - lambda * Ulcer of that book.
# net_pnl is a CUMULATIVE total return over the whole sim (hundreds of %), Ulcer is a
# level (~0.1-0.3), so lambda must be large to give drawdown real weight: 12.4 puts the
# Ulcer term at ~20-30% of a typical net_pnl (exp_16 setting), 1.0 would leave it inert.
TK_MODE = FITNESS_METRIC in ("tk_martin", "tk_pnl_ulcer")
TK_ULCER_LAMBDA = float(os.environ.get("ALPHA_ULCER_LAMBDA", "12.4"))
TK_TOPK = int(os.environ.get("ALPHA_TK_TOPK", "10"))
TK_NDROP = int(os.environ.get("ALPHA_TK_NDROP", "1"))
TK_FEE = float(os.environ.get("ALPHA_TK_FEE_BPS", "3")) / 10000.0
# Fail loud at import if the fitness key is unknown: the old out.get(METRIC, calmar)
# fallback silently optimized calmar when METRIC was missing (e.g. tk_pnl_ulcer on a
# contour without the branch), and 'mdd' would have maximized drawdown (wrong sign).
_VALID_FITNESS = {"calmar", "sharpe", "net_pnl", "sortino", "rank_ic",
                  "ricir", "martin", "tk_martin", "tk_pnl_ulcer"}
if FITNESS_METRIC not in _VALID_FITNESS:
    raise ValueError(
        f"ALPHA_FITNESS_METRIC={FITNESS_METRIC!r} is not a recognized fitness metric; "
        f"valid: {sorted(_VALID_FITNESS)}")
# Recency half-life (trading days) for the "ricir" fitness: a bar HL days old weighs 0.5.
FITNESS_HALFLIFE = float(os.environ.get("ALPHA_FITNESS_HALFLIFE", "252"))
# Pre-backtest clone gate (2026-07-09, exp_11; QuantaAlpha-style reject-and-rewrite):
# when ALPHA_CLONE_CACHE points to a directory, every valid candidate's rank signature
# (last CLONE_SIG_BARS bars of cross-sectional ranks) is cached, and a new candidate
# whose signature correlates >= ALPHA_CLONE_CORR with a cached one is rejected EARLY
# (before the expensive walk-forward) UNLESS it improves that clone-family's fitness —
# hill-climbing survives, budget-burning re-spellings do not.
CLONE_CACHE = os.environ.get("ALPHA_CLONE_CACHE", "").strip()
CLONE_CORR = float(os.environ.get("ALPHA_CLONE_CORR", "0.95"))
CLONE_SIG_BARS = int(os.environ.get("ALPHA_CLONE_SIG_BARS", "252"))
# Penalty per 1x of ANNUAL gross turnover of the tail-signal book (see calibration in
# scripts/calibrate_fitness_exp9.py before changing).
TURNOVER_PENALTY = float(os.environ.get("ALPHA_TURNOVER_PENALTY", "0.005"))
SIGNAL_TAIL = float(os.environ.get("ALPHA_SIGNAL_TAIL", "1.0"))
# exp_14 contour: side of the fitness overlay. "ls" (default) is the dollar-neutral
# tail spread; "long" is the ТЗ-п.10 long-only book (top tail invested, rest at RUONIA,
# market beta included) — pair with ALPHA_BOOK=long in the simulator.
OVERLAY_SIDE = os.environ.get("ALPHA_OVERLAY_SIDE", "ls").strip().lower()
# martin fitness knobs: half-year blocks, recency half-life in blocks (~252 bars),
# dispersion penalty (0.5 was the best transfer in the pre-flight sweep)
MARTIN_BLOCK = int(os.environ.get("ALPHA_MARTIN_BLOCK", "126"))
MARTIN_HALFLIFE_BLOCKS = float(os.environ.get("ALPHA_MARTIN_HALFLIFE_BLOCKS", "2.0"))
MARTIN_LAMBDA_D = float(os.environ.get("ALPHA_MARTIN_LAMBDA_D", "0.5"))
OVERLAY_FEE = 0.0003
SENTINEL = -10.0
_RATIO_KEYS = ("fitness", "sharpe", "calmar", "sortino", "rank_ic", "ic", "icir",
               "rank_icir", "rank_icir_recency", "martin_recency")
_MISSING = object()


def _sentinels() -> dict[str, float]:
    out = {k: SENTINEL for k in _RATIO_KEYS}
    out.update({
        "mdd": 1.0, "net_pnl": -1.0, "ic_tstat": 0.0, "pos_ic_bars": 0.0,
        "quantile_spread": 0.0, "coverage": 0.0, "ic_decay_horizon": 1.0,
        "factor_autocorr": 0.0, "is_valid": 0.0, "signal_turnover_ann": 0.0,
        "style_max_corr": 1.0, "clone_rejected": 0.0, "pit_fill_frac": 0.0,
    })
    # TK contour requires the tk_* metric card (metrics.yaml of alpha_factors_tk_ulcer);
    # an early sentinel return must still carry those keys or EnsureMetricsStage raises
    # "Missing required metric keys" and the candidate dies on an exception path instead
    # of being cleanly recorded as invalid (is_valid=0, filtered by the acceptor).
    if TK_MODE:
        out.update({"tk_martin": SENTINEL, "tk_ulcer": 1.0, "tk_cagr": SENTINEL,
                    "tk_ruonia_cagr": 0.0, "tk_turnover_ann": 0.0, "tk_swaps": 0.0})
    return out


def _to_wide(result) -> pd.DataFrame:
    if isinstance(result, pd.DataFrame):
        return result.iloc[:, 0].unstack("secid") if isinstance(result.index, pd.MultiIndex) else result
    if isinstance(result, pd.Series) and isinstance(result.index, pd.MultiIndex):
        return result.unstack("secid")
    raise ValueError("factor must return a wide (begin x secid) frame or a (begin, secid) Series")


def pit_fill_fraction(factor: pd.DataFrame, listed: pd.DataFrame) -> float:
    """Share of non-listed (structurally absent) cells the factor assigns a finite value.

    A point-in-time-clean factor abstains (NaN) on a name it is not trading, so this is 0.0.
    The unstack(...).fillna(0) look-ahead idiom paints every pre-listing / post-delisting
    cell with a number, so this approaches 1.0. `listed` is ret.notna() aligned to `factor`.
    """
    nonlive = ~listed
    n = float(nonlive.to_numpy().sum())
    if n <= 0.0:
        return 0.0
    return float((factor.notna() & nonlive).to_numpy().sum()) / n


def _signal_weights_wide(factor: pd.DataFrame, listed: pd.DataFrame,
                         tail: float) -> pd.DataFrame:
    """Vectorized twin of tz_sim.target_weights_signal (pre-threshold, pre-cap).

    rank -> centered confidence s -> (optional tail mask, re-demeaned) -> w = s/sum|s|.
    Used for the fitness turnover penalty; the simulator itself keeps its own loop.
    """
    ranks = factor.where(listed).rank(axis=1, pct=True)
    s = 2.0 * ranks - 1.0
    s = s.sub(s.mean(axis=1), axis=0)
    if tail < 1.0 - 1e-12:
        keep = (ranks <= tail) | (ranks > 1.0 - tail)   # symmetric, mirrors tz_sim
        s = s.where(keep)
        s = s.sub(s.mean(axis=1), axis=0)
    s = s.fillna(0.0)
    denom = s.abs().sum(axis=1)
    return s.div(denom.where(denom > 1e-12), axis=0).fillna(0.0)


def _signal_weights_long(factor: pd.DataFrame, listed: pd.DataFrame,
                         tail: float, cap: float = 0.20) -> pd.DataFrame:
    """Long-only tail book (exp_14 contour): equal weights on the top `tail` fraction
    of the day's ranking, per-name cap (ТЗ п.10), the remainder stays in cash.

    w_i = min(1/n_top, cap) for names ranked above 1-tail, 0 otherwise; sum w <= 1.
    """
    ranks = factor.where(listed).rank(axis=1, pct=True)
    top = ranks > 1.0 - tail
    n_top = top.sum(axis=1)
    w = top.astype(float).div(n_top.where(n_top > 0), axis=0).clip(upper=cap)
    return w.fillna(0.0)


def _style_max_corr(factor: pd.DataFrame, panel: pd.DataFrame,
                    ret_wide: pd.DataFrame) -> float:
    """MAP axis (exp_11): |cross-sectional Spearman| of the factor to its NEAREST
    canonical style anchor (momentum 12-1, 1m reversal, 21d vol, 250d beta, Amihud),
    mean over bars. ~0 = a mechanism unlike any canonical style, ~1 = a style clone.
    Replaces complexity_score as the third niche axis so the archive separates
    MECHANISMS, not spellings (exp_9: momentum clones spread over all cells).
    Returns 1.0 on failure (broken metrics must not be rewarded with a 'novel' cell).
    """
    try:
        mkt = market_return(panel)
        px = panel["adj_close"].unstack("secid").reindex(columns=ret_wide.columns)
        value = panel["value"].unstack("secid").reindex(columns=ret_wide.columns)
        anchors = {
            "momentum": px.shift(21) / px.shift(252) - 1.0,
            "reversal": -(px / px.shift(21) - 1.0),
            "volatility": ret_wide.rolling(21, min_periods=10).std(),
            "beta": ret_wide.rolling(250, min_periods=125).cov(mkt)
                    .div(mkt.rolling(250, min_periods=125).var(), axis=0),
            "liquidity": (ret_wide.abs() / value.where(value > 0))
                         .rolling(21, min_periods=10).mean(),
        }
        best = 0.0
        for anchor in anchors.values():
            c = _xs_corr(factor, anchor, method="spearman").dropna()
            if len(c) >= 60:
                best = max(best, abs(float(c.mean())))
        return float(min(best, 1.0))
    except Exception:  # noqa: BLE001 - the axis must never crash the validator
        return 1.0


def _clone_signature(factor: pd.DataFrame, listed: pd.DataFrame) -> np.ndarray:
    """Normalized rank fingerprint of the factor's recent cross-sectional behavior.

    Last CLONE_SIG_BARS bars of percentile ranks (NaN -> 0.5 neutral), flattened and
    z-scored, so the correlation of two signatures is a plain dot product / length.
    All candidates in a run share the panel grid, so signatures are comparable.
    """
    ranks = factor.where(listed).rank(axis=1, pct=True).iloc[-CLONE_SIG_BARS:]
    v = ranks.fillna(0.5).values.astype(np.float32).ravel()
    sd = float(v.std())
    if sd < 1e-9:
        return np.zeros_like(v)
    return (v - v.mean()) / sd


def _clone_scan(sig: np.ndarray) -> tuple[float, float]:
    """Best (corr, cached_fitness) over the cache; (-1, -inf) when nothing matches."""
    from pathlib import Path
    best_corr, best_fit = -1.0, -np.inf
    n = float(len(sig))
    for p in Path(CLONE_CACHE).glob("*.npz"):
        try:
            z = np.load(p)
            cached = z["sig"]
            if cached.shape != sig.shape:
                continue
            corr = float(np.dot(cached, sig) / n)
            if corr >= CLONE_CORR and float(z["fitness"]) > best_fit:
                best_corr, best_fit = corr, float(z["fitness"])
        except Exception:  # noqa: BLE001 - a torn write must not kill the validator
            continue
    return best_corr, best_fit


def _clone_save(sig: np.ndarray, fitness: float) -> None:
    """Atomically record a signature (sha1 of bytes -> idempotent, race-safe)."""
    import hashlib
    from pathlib import Path
    d = Path(CLONE_CACHE)
    d.mkdir(parents=True, exist_ok=True)
    name = hashlib.sha1(sig.tobytes()).hexdigest()[:16]
    tmp = d / f".{name}.{os.getpid()}.tmp.npz"
    np.savez(tmp, sig=sig, fitness=np.float32(fitness))
    os.replace(tmp, d / f"{name}.npz")


def _overlay_net(w_sig: pd.DataFrame, ret_wide: pd.DataFrame,
                 panel: pd.DataFrame) -> pd.Series:
    """Honest tail-signal overlay returns: T+2 fills, 3 bps on |dw|, spread carry."""
    from factor_portfolio import ls_frictions as fr
    exec_w = w_sig.shift(EVAL_PROTOCOL.exec_lag_bars).fillna(0.0)
    gross = (exec_w * ret_wide.fillna(0.0)).sum(axis=1)
    dw = (exec_w - exec_w.shift(1).fillna(0.0)).abs().sum(axis=1)
    carry = fr.short_carry_cost(exec_w, panel)
    return gross - OVERLAY_FEE * dw - carry.reindex(gross.index).fillna(0.0)


def _overlay_net_long(w_sig: pd.DataFrame, ret_wide: pd.DataFrame,
                      panel: pd.DataFrame) -> pd.Series:
    """Long-only book returns for the martin fitness (exp_14, ALPHA_OVERLAY_SIDE=long).

    Full economics of ТЗ п.10 «лонги»: the invested fraction earns the stocks (market
    beta INCLUDED — the objective is total return over cash), the idle fraction accrues
    the full RUONIA rate; T+2 fills, 3 bps on |dw|, no short leg and no borrow.
    """
    from foundation.market_series import ruonia_daily_rate
    exec_w = w_sig.shift(EVAL_PROTOCOL.exec_lag_bars).fillna(0.0)
    invested = exec_w.sum(axis=1).clip(upper=1.0)
    gross = (exec_w * ret_wide.fillna(0.0)).sum(axis=1)
    rate = ruonia_daily_rate(panel).reindex(gross.index).fillna(0.0)
    cash_leg = (1.0 - invested) * rate
    dw = (exec_w - exec_w.shift(1).fillna(0.0)).abs().sum(axis=1)
    return gross + cash_leg - OVERLAY_FEE * dw


def _block_upis(net: pd.Series) -> np.ndarray:
    """Martin ratio (UPI = ann. return / Ulcer index) per MARTIN_BLOCK bars, newest last."""
    v = net.dropna().values
    n_blocks = len(v) // MARTIN_BLOCK
    if n_blocks < 2:
        return np.array([])
    v = v[len(v) - n_blocks * MARTIN_BLOCK:]
    upis = []
    for b in range(n_blocks):
        r = v[b * MARTIN_BLOCK:(b + 1) * MARTIN_BLOCK]
        path = np.cumprod(1.0 + r)
        if path[-1] <= 0:
            upis.append(-10.0)
            continue
        ann = path[-1] ** (252.0 / MARTIN_BLOCK) - 1.0
        peak = np.maximum.accumulate(path)
        ulcer = float(np.sqrt(np.mean(((path - peak) / peak) ** 2)))
        upis.append(float(np.clip(ann / ulcer, -10.0, 10.0)) if ulcer > 1e-6 else 0.0)
    return np.asarray(upis)


def _recency_martin(net: pd.Series) -> float:
    """Recency-weighted mean of block UPIs minus the dispersion penalty (exp_12 core)."""
    upis = _block_upis(net)
    if len(upis) < 2:
        return SENTINEL
    age = np.arange(len(upis), dtype=float)[::-1]
    w = 0.5 ** (age / max(MARTIN_HALFLIFE_BLOCKS, 1e-9))
    mu = float(np.average(upis, weights=w))
    sd = float(np.sqrt(np.average((upis - mu) ** 2, weights=w)))
    return mu - MARTIN_LAMBDA_D * sd


def _recency_icir(ics: pd.Series, halflife: float) -> float:
    """Annualized RankICIR with exponential recency weights (bar HL days old weighs 0.5)."""
    v = ics.dropna().values
    if len(v) < 20:
        return SENTINEL
    age = np.arange(len(v), dtype=float)[::-1]
    w = 0.5 ** (age / max(halflife, 1.0))
    mu = float(np.average(v, weights=w))
    sd = float(np.sqrt(np.average((v - mu) ** 2, weights=w)))
    return float(mu / sd * np.sqrt(252.0)) if sd > 1e-12 else SENTINEL


def _sortino(net: np.ndarray, annual_days: int = 252) -> float:
    r = net[np.isfinite(net)]
    if r.size < 2:
        return SENTINEL
    downside = r[r < 0]
    ds = float(downside.std()) if downside.size else 0.0
    return float(r.mean() / ds * np.sqrt(annual_days)) if ds > 1e-12 else SENTINEL


def _tk_card_from_book(card: dict) -> dict:
    """Карта tk_* из карты книги top-k/drop-n (simulate_topk_dropout).

    До 2026-07-28 эти поля пересчитывались из результата walk-forward (_tk_card_from_wf,
    удалена): приспособленность и поставляемая книга расходились, см. П-5 отчёта об аудите.
    Теперь источник один, поэтому пересчитывать нечего, поля берутся из карты как есть."""
    return {"tk_martin": float(np.clip(card["martin"], -50.0, 50.0)),
            "tk_ulcer": float(card["ulcer"]),
            "tk_cagr": float(card["cagr"]),
            "tk_ruonia_cagr": float(card["ruonia_cagr"]),
            "tk_turnover_ann": float(card["turnover_ann"]),
            "tk_swaps": float(card["swaps"])}


def validate(context, result=_MISSING) -> dict[str, float]:
    """Score one candidate factor. Accepts validate(panel, F) or validate(F) (loads the panel)."""
    try:
        if result is _MISSING:  # non-contextual fallback: only the factor was passed
            result = context
            from foundation.panel_loader import load_panel
            context = load_panel(os.environ.get("ALPHA_FITNESS_PARTITION", "train"),  # type: ignore[arg-type]
                                 include_warmup=True)
            fitness_end = os.environ.get("ALPHA_FITNESS_END", "").strip()
            if fitness_end:  # keep the manual-harness path on the fitness span too
                context = context[context.index.get_level_values("begin")
                                  <= pd.Timestamp(fitness_end)]

        panel = context
        ret_wide = panel["ret"].unstack("secid")
        factor = _to_wide(result).astype(float).reindex(columns=ret_wide.columns)

        # IC target under the configured mode: beta-residual vs the market (default),
        # raw, or excess over the RUONIA cash rate (ALPHA_TARGET_MODE=ruonia_excess).
        target = ic_target(ret_wide, panel,
                           beta_window_bars=EVAL_PROTOCOL.beta_window_bars)

        listed = ret_wide.notna()
        # Point-in-time mask: a not-yet-listed / delisted name (ret is NaN) can never enter a
        # cross-section. Masking here makes the whole fitness point-in-time — the book, the IC
        # series and the turnover book all see NaN where a name is not trading, exactly as a
        # live desk would. pit_fill_frac records how much of the RAW factor sat on non-live
        # cells (diagnostic only; the module note explains why it is not a gate) and stays on
        # the STRUCTURAL listing mask: painting an illiquid but listed name is not a leak.
        pit_fill_frac = pit_fill_fraction(factor, listed)
        # П-23: вселенная оценивания это не список имён панели, а членство по ликвидности,
        # пересчитанное на каждом баре (оборот, история, доля торговых баров). Маска ставится
        # здесь, поэтому ранги, IC, оборот и книга видят одну кросс-секцию.
        listed = liquid_mask(panel)
        factor = factor.where(listed)

        cov = (factor.notna() & listed).sum(axis=1) / listed.sum(axis=1).replace(0, np.nan)
        coverage = float(cov.dropna().mean()) if cov.notna().any() else 0.0

        # Scheme step 4 before step 5: cheap read-outs first, the expensive walk-forward
        # only for candidates that cover the universe at all.
        if coverage < COVERAGE_MIN:
            out = _sentinels()
            out["coverage"] = coverage
            return out

        rep = ic_report(factor, target)

        # ricir components: recency-weighted daily RankIC series + tail-book turnover.
        skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
        ics = ic_series(factor, target.shift(-skip), method="spearman")
        rank_icir_recency = _recency_icir(ics, FITNESS_HALFLIFE)
        if OVERLAY_SIDE == "long":
            w_sig = _signal_weights_long(factor, listed, SIGNAL_TAIL)
        else:
            w_sig = _signal_weights_wide(factor, listed, SIGNAL_TAIL)
        signal_turnover_ann = float(
            w_sig.diff().abs().sum(axis=1).iloc[1:].mean() * 252.0)

        # martin components (exp_12/14): recency-Martin of the honest book overlay
        # (dollar-neutral tail spread, or the long-only ТЗ book when OVERLAY_SIDE=long).
        martin_recency = SENTINEL
        if FITNESS_METRIC == "martin":
            if OVERLAY_SIDE == "long":
                net_overlay = _overlay_net_long(w_sig, ret_wide, panel)
            else:
                net_overlay = _overlay_net(w_sig, ret_wide, panel)
            martin_recency = float(_recency_martin(net_overlay))

        # Pre-backtest clone gate (ricir/martin modes: their fitness is known before
        # the walk-forward). A near-duplicate of a cached candidate that does NOT
        # improve the family's fitness is rejected here, before the expensive sim.
        clone_sig = None
        if FITNESS_METRIC == "martin":
            fitness_pre = martin_recency - TURNOVER_PENALTY * signal_turnover_ann
        else:
            fitness_pre = (float(rank_icir_recency)
                           - TURNOVER_PENALTY * signal_turnover_ann)
        if CLONE_CACHE and FITNESS_METRIC in ("ricir", "martin"):
            clone_sig = _clone_signature(factor, listed)
            corr, cached_fit = _clone_scan(clone_sig)
            if corr >= CLONE_CORR and fitness_pre <= cached_fit + 1e-6:
                out = _sentinels()
                out.update({
                    "coverage": coverage, "clone_rejected": 1.0,
                    "rank_icir_recency": float(rank_icir_recency),
                    "martin_recency": float(martin_recency),
                    "signal_turnover_ann": signal_turnover_ann,
                    "rank_ic": float(rep["rank_ic"]),
                    "factor_autocorr": float(rep["factor_autocorr"]),
                    "ic_decay_horizon": float(rep["ic_decay_horizon"]),
                })
                return out

        # Приспособленность считается на ПОСТАВЛЯЕМОЙ книге: long-only top-k/drop-n
        # (механика qlib TopkDropoutStrategy), k=10, n_drop=1, комиссия 3bp, один проход с
        # SIM_START (2014-01-01). Так предписывают П-4 и П-5 отчёта об аудите
        # (docs/fitness_and_selection_audit.pdf).
        #
        # П-4: walk-forward в приспособленности не давал out-of-sample. Скользящее окно
        # даёт его только тогда, когда в окне обучения что-то оценивается и применяется
        # вперёд; формула фактора фиксирована до контакта с данными, оценивался только
        # top_k, а он на 30-барном блоке не разрешается. Замер: run_walkforward с сеткой из
        # одного значения даёт побитово тот же путь капитала, что один сплошной вызов
        # симулятора (максимум разницы 0.000e+00 на 2521 баре).
        # П-5: до этой правки кандидат ранжировался по книге tz_sim (top_k из сетки, порог
        # ребалансировки 1%), а поставлялся в книге top-10/drop-1 из simulate_topk_dropout,
        # и расхождение нигде не контролировалось. Критерий приёмки из отчёта: метрики
        # приспособленности и финальной таблицы метрик на одном факторе совпадают до
        # машинной точности, что и даёт общий вызов одной функции.
        m = simulate_topk_dropout(factor, panel, k=TK_TOPK, n_drop=TK_NDROP,
                                  fee=TK_FEE, sim_start=SIM_START)
        sharpe = float(m["sharpe"])
        calmar = float(m["calmar"])
        net = m["net"].fillna(0.0)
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
            "rank_icir_recency": float(rank_icir_recency),
            "martin_recency": float(martin_recency),
            "signal_turnover_ann": signal_turnover_ann,
            "style_max_corr": _style_max_corr(factor, panel, ret_wide),
            "pit_fill_frac": float(pit_fill_frac),
        }
        if TK_MODE:
            out.update(_tk_card_from_book(m))
        # fitness = the metric named by ALPHA_FITNESS_METRIC (calmar default; sharpe,
        # rank_ic and net_pnl selectable for A/B evolution-direction experiments).
        # rank_ic is scaled x100 (units: RankIC percentage points): raw daily RankICs live
        # in 0.01-0.04 — a near-flat fitness landscape whose deltas also sat below the
        # PROMPT-side significant_change=0.05 marker (metrics.yaml; the engine's archive
        # acceptance uses a strict > and never reads it). The first exp_4 attempt starved
        # on that flat landscape (8750 orphaned mutations by generation 5) before scaling.
        # "ricir": annualized recency RankICIR minus the turnover penalty (exp_11 contour).
        # "martin": recency-Martin of the overlay minus the turnover penalty (exp_12).
        if FITNESS_METRIC == "tk_martin":
            out["fitness"] = float(out["tk_martin"])
        elif FITNESS_METRIC == "tk_pnl_ulcer":
            # net_pnl - lambda*Ulcer той же книги top-k/drop-n, что и остальные метрики.
            out["fitness"] = float(m["net_pnl"] - TK_ULCER_LAMBDA * m["ulcer"])
        elif FITNESS_METRIC in ("ricir", "martin"):
            out["fitness"] = float(fitness_pre)
        else:
            # FITNESS_METRIC was validated against _VALID_FITNESS at import, so it is
            # always present here; no silent calmar fallback.
            out["fitness"] = float(out[FITNESS_METRIC])
            if FITNESS_METRIC == "rank_ic":
                out["fitness"] *= 100.0

        # Lenient archive-validity: the candidate ran, covers enough names, and trades a live
        # book. The statistical admission gates (t-stat, ICIR, ADF, DSR, PBO) are Stage 2.
        runnable = (coverage >= COVERAGE_MIN and calmar > SENTINEL + 1e-6
                    and float(net.std()) > 0 and out["rank_ic"] == out["rank_ic"])
        out["is_valid"] = 1.0 if runnable else 0.0
        out["clone_rejected"] = 0.0
        if clone_sig is not None and runnable:
            try:
                _clone_save(clone_sig, fitness_pre)
            except OSError:
                pass  # a full/broken cache dir must not invalidate the candidate

        for k, v in out.items():
            if v is None or (isinstance(v, float) and not np.isfinite(v)):
                out[k] = SENTINEL if k in _RATIO_KEYS else 0.0
        return out
    except Exception:
        return _sentinels()
