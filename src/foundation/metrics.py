"""R(τ) aggregation, hard gates, and behaviour coordinates.

Pure functions over the metric dicts produced by `foundation.backtest`.
The primary selection metric is val_fitness — train_fitness is kept for
diagnostics only.
"""
from __future__ import annotations

import ast
import json
import math
import os
from typing import Mapping

import numpy as np

# ─── Fitness formula V6 (2026-05-16 PnL-dominant) ────────────────────────────
#
# DESIGN per user request 2026-05-16:
#   1. PnL must DOMINATE raw_score (V5: PnL ~25% of score; V6: ~70%).
#   2. Across epochs, PnL progression must produce a visible fitness jump.
#   3. Static weights, no z-norm, no caps, fitness strictly > 0 (softplus).
#   4. STRONGER MDD penalty so overfitting on val gets suppressed.
#   5. STRICTER PnL gate (+3% on val) — cut noise / overfit strategies.
#
# CHANGES V5 → V6:
#   - net_pnl_portfolio  15.0 → 50.0  (×3.3 → main driver: +10pp PnL = +5 fit)
#   - alpha               8.0 → 12.0  (+50% — alpha tracks PnL closely)
#   - sharpe_ruonia       2.0 →  1.0  (-50% — half-weight, diversifier only)
#   - calmar              0.5 →  0.2  (-60% — small bonus)
#   - green_share         1.5 →  0.8  (-47%)
#   - pw_f1               1.5 →  0.5  (-67%)
#   - win_rate_mean_22    1.0 →  0.3  (-70%)
#   - red_share           1.5 →  0.8  (sym to green)
#   - abs_beta            2.0 →  1.5
#   - abs_mdd             3.0 →  5.0  (+67% — STRONG MDD penalty)
#   - GATES.net_pnl_min   0.0001 → 0.03  (require ≥+3% PnL on val to enter archive)
#   - GATES.mdd_floor    -0.40 → -0.30  (tighter)
#
# Champion typical (PnL +25%, Sharpe 1.6, Calmar 10, MDD -2%, α +10%):
#   PnL:        50.0 × 0.25 = +12.50   ← DOMINANT (71% of positive contribution)
#   alpha:      12.0 × 0.10 =  +1.20
#   Sharpe:      1.0 × 1.60 =  +1.60
#   Calmar:      0.2 × 10.0 =  +2.00
#   green(10/22): 0.8 × 0.45 = +0.36
#   pwf1:        0.5 × 0.20 = +0.10
#   winrate:     0.3 × 0.30 = +0.09
#   −mdd:       -5.0 × 0.02 = -0.10
#   −beta:      -1.5 × 0.03 = -0.05
#   raw_score ≈ +17.7  →  fitness ≈ +17.7 (linear in softplus for x > 5)
#
# Comparison vs PnL +35% (delta +10pp):
#   PnL:        50.0 × 0.35 = +17.50   (+5.0 over previous)
#   → fitness rises by ~5 → clearly visible across epochs.
#
# Properties:
#   • PnL gives ~71% of the positive raw_score on a typical champion
#   • +10pp PnL increase → +5 fitness (vs V5 where same +10pp gave +1.5)
#   • Strict val PnL > +3% gate filters strategies that may collapse on test
#   • Strong MDD penalty (×5) discourages high-PnL/high-drawdown overfit
# ─────────────────────────────────────────────────────────────────────────────

_DEFAULT_WEIGHTS = {
    # ─── V7 (2026-05-16) — PnL-dominant + anti-overfit balance.
    # After observing val/test gap on V6.5 (val PnL +23.23% → test +11.28%):
    # - Kept PnL=50 as dominant (per user request)
    # - Restored Sharpe weight from 1.0 → 2.0 (seed5-style stability matters)
    # - Reduced abs_mdd 15→10 (heavy MDD penalty crushed high-PnL strategies
    #   without actually fixing overfit — only PENALTY_LAMBDA + train gates help)
    # - Real overfit defense lives in:
    #   (a) GATES.train_sharpe_min / train_pnl_min (hard reject)
    #   (b) PENALTY_LAMBDA=0.05 (complexity penalty)
    #   (c) prompt anti-overfit recipe from seed5
    # ───── DOMINANT driver: PnL ─────
    "net_pnl_portfolio":   50.0,    # MAIN — +10pp PnL → +5.0 raw_score
    "alpha":               12.0,    # PnL-RUONIA tracker; secondary to PnL
    # ───── Secondary: risk-adjusted views (stability discriminator) ─────
    "sharpe_ruonia":        2.0,    # ↑ from V6 (1.0) — seed5 has 0.63 test Sharpe
                                    # and beats evolved -0.10 to +0.23 range;
                                    # rewarding stability bias toward seed5-style.
    "calmar":               0.3,    # ↑ slightly from V6 (0.2)
    # ───── Quality / coverage drivers — SMALL bonus only ─────
    "green_share":          1.0,    # green/22 — broader coverage = more robust
    "pw_f1":                0.5,    # profit-weighted F1
    "win_rate_mean_22":     0.3,    # raw win rate / 100
    # ───── Penalties (subtracted; risk-control axis for diversity) ─────
    "red_share":            1.0,    # red/22 — symmetric to green
    "abs_beta":             1.5,    # |β_IMOEX| — market-neutrality
    "abs_mdd":             10.0,    # |max_drawdown| — MODERATE (↓ from 15)
                                    # 15 was too crushing for high-PnL strategies;
                                    # 10 keeps risk control without dominating.
}


def _load_weights() -> dict[str, float]:
    """Optional env override for fitness sweeps.

    Set ALPHA_PAIRS_WEIGHTS_JSON to a JSON object containing weight keys
    to override individual weights. Unspecified keys keep their defaults.
    Used by scripts/fitness_sweep.sh to run multiple weight configurations
    against the same evolution pipeline.
    """
    raw = os.environ.get("ALPHA_PAIRS_WEIGHTS_JSON")
    if not raw:
        return dict(_DEFAULT_WEIGHTS)
    try:
        override = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return dict(_DEFAULT_WEIGHTS)
    merged = dict(_DEFAULT_WEIGHTS)
    for k, v in override.items():
        try:
            merged[k] = float(v)
        except (TypeError, ValueError):
            continue
    return merged


WEIGHTS = _load_weights()

# Code-complexity penalty: re-enabled 2026-05-16 to discourage val-overfit
# via complex strategies. Complex strategies with many parameters tend to
# overfit on val and crash on test. Penalty is subtracted from raw_score
# in compute_r_tau. Pre-V6 was 0.0 (disabled).
#
# Typical penalty for seed5 (75 LOC, 3 params, 3 funcs):
#   0.05 × (0.001×75 + 0.05×3 + 0.05×log(4))  = 0.05 × 0.294 = 0.015
# Typical penalty for evolved strategy (200 LOC, 8 params, 6 funcs):
#   0.05 × (0.001×200 + 0.05×8 + 0.05×log(7)) = 0.05 × 0.697 = 0.035
# So evolved strategies lose ~0.02-0.03 fit vs seeds — small but biases
# toward simpler designs when val PnL is comparable.
PENALTY_LAMBDA = 0.05
PENALTY_COEFFS = {"loc": 0.001, "params": 0.05, "func": 0.05}

# DEFAULT_STATS retained for backward-compat only — pop_stats.py imports it.
# Not used by compute_r_tau anymore (raw-metric formula, no z-norm).
DEFAULT_STATS = {
    "net_pnl_portfolio": (0.20, 0.40),
    "sharpe_ruonia":     (0.50, 0.80),
    "calmar":            (0.40, 0.70),
    "alpha":             (0.05, 0.10),
    "win_rate_mean_22":  (45.0, 8.0),
    "neg_abs_beta":      (-0.30, 0.20),
    "pw_f1":             (0.40, 0.15),
}

# Caps retired in V3 — no upper clip applied. Kept as empty dict for
# backward-compat (pop_stats.record_metrics references it; with empty dict,
# `cap is not None` is False, so no clipping happens there either).
FITNESS_CAPS_UPPER: dict[str, float] = {}

GATES = {
    "net_pnl_min":     0.03,     # ≥+3% val PnL (per user 2026-05-16):
                                 # barely-positive strategies often flip
                                 # to negative on test; +3% is the minimum
                                 # for a signal that survives 1-year OOS variance.
    "mdd_floor":      -0.30,     # MDD must not exceed −30% (tighter than V5's -0.40)
    "winrate_min":      5.0,     # per-day win rate ≥ 5%
    "signal_std_min":   0.0,     # anti-constant signal
    "max_corr":         0.85,    # anti-duplicate
    "green_min":        3.0,     # ≥ 3 profitable pairs of 22
    # 2026-05-16 — Train↔val consistency gates (anti-overfit):
    "train_sharpe_min":  0.3,    # strategy must work in-sample (train Sharpe > 0.3).
                                 # Rejects strategies that "won" val by chance —
                                 # if 10 years of train don't deliver positive
                                 # risk-adjusted return, val win is overfit/luck.
    "train_pnl_min":     0.0,    # train cumulative PnL > 0 over 10y.
                                 # No-brainer: strategy that lost money in-sample
                                 # over a decade isn't really profitable.
}


def _softplus(x: float) -> float:
    """Numerically stable softplus: log(1 + exp(x)).

    Returns strictly positive value for any real x.
    - x ≫ 0 (e.g. champion): returns ≈ x (linear, no cap)
    - x ≈ 0: returns ≈ 0.693 (log 2)
    - x ≪ 0 (penalized): returns ≈ exp(x) → small but positive
    """
    if x > 30.0:
        return x  # exp(30) ≈ 1e13, log(1+x) ≈ x within float precision
    if x < -30.0:
        return math.exp(x)  # log(1+exp(x)) ≈ exp(x) for x ≪ 0
    return math.log1p(math.exp(x))


def compute_r_tau(metrics: Mapping[str, float], code: str = "",
                  archive_corr: float = 0.0,
                  pop_stats: Mapping[str, tuple[float, float]] | None = None,
                  ) -> tuple[float, dict[str, float]]:
    """R(τ) fitness aggregation — V3 (always-positive, no caps).

    Formula:
        raw_score = Σ w_i · max(0, metric_i)  −  Σ p_j · |penalty_j|
        fitness   = softplus(raw_score)  ∈ (0, +∞)

    Properties:
        • Always strictly positive (softplus output).
        • No clipping — raw metric values flow directly into the score.
        • Linear regime for raw_score ≫ 0: each additional unit of metric
          adds exactly its weight to the fitness number.
        • Exponentially attenuated for raw_score ≪ 0: bad strategies
          land at small positive fitness (e.g. 0.05–0.5), so MAP-Elites
          can still rank them.

    Arguments retained for backward-compat:
        archive_corr — not used in V3 (was an archive-overlap penalty
            plumb-through; archive de-duplication happens elsewhere).
        pop_stats — not used in V3 (no z-normalization). Population-relative
            calibration is removed because it caused fitness drift as the
            archive grew. Absolute weights are tuned for our metric ranges.
    """
    _ = archive_corr, pop_stats  # accepted but unused in V3

    n_pairs = max(float(metrics.get("n_pairs", 1.0)), 1.0)

    def _f(key: str, default: float = 0.0) -> float:
        """Safe float coercion with NaN/inf fallback."""
        try:
            v = float(metrics.get(key, default))
        except (TypeError, ValueError):
            return default
        return v if math.isfinite(v) else default

    pnl       = _f("net_pnl_portfolio")
    sharpe    = _f("sharpe_ruonia")
    calmar    = _f("calmar")
    alpha     = _f("alpha")
    winrate   = _f("win_rate_mean_22") / 100.0
    pwf1      = _f("pw_f1")
    green     = _f("green_22") / n_pairs
    red       = _f("red_22") / n_pairs
    abs_beta  = abs(_f("beta"))
    abs_mdd   = abs(_f("max_drawdown"))

    # POSITIVE TERMS — each clamped at 0 from below (only positive metrics
    # contribute; negative metrics simply don't add anything, but they're
    # not used to subtract from the score either — that's penalty's job).
    parts = {
        "pnl":      WEIGHTS["net_pnl_portfolio"]    * max(0.0, pnl),
        "sharpe":   WEIGHTS["sharpe_ruonia"]        * max(0.0, sharpe),
        "calmar":   WEIGHTS["calmar"]               * max(0.0, calmar),
        "alpha":    WEIGHTS["alpha"]                * max(0.0, alpha),
        "winrate":  WEIGHTS["win_rate_mean_22"]     * max(0.0, winrate),
        "pwf1":     WEIGHTS["pw_f1"]                * max(0.0, pwf1),
        "green":    WEIGHTS["green_share"]          * green,
        # PENALTIES — always non-positive contributions:
        "red":     -WEIGHTS["red_share"]            * red,
        "beta":    -WEIGHTS["abs_beta"]             * abs_beta,
        "mdd":     -WEIGHTS["abs_mdd"]              * abs_mdd,
    }
    raw_score = sum(parts.values())

    # Optional code-complexity penalty (currently disabled, λ=0)
    if PENALTY_LAMBDA > 0 and code:
        loc = code.count("\n") + 1
        n_params, n_funcs = _ast_features(code)
        penalty = (PENALTY_COEFFS["loc"] * loc
                   + PENALTY_COEFFS["params"] * n_params
                   + PENALTY_COEFFS["func"] * np.log1p(n_funcs))
        raw_score -= PENALTY_LAMBDA * penalty
        parts["complexity_penalty"] = -PENALTY_LAMBDA * penalty

    # Softplus → strictly positive fitness, no caps, linear for large raw_score
    fitness = _softplus(raw_score)
    parts["raw_score"] = raw_score
    parts["fitness"] = fitness

    return float(fitness), parts


def _gate_override(name: str, default: float) -> float:
    """Optional env-based override for a hard-gate threshold.

    Reads ALPHA_PAIRS_GATE_<NAME_UPPER> from the environment. Used by
    Experiment 2's launch wrapper to relax the gates so the extended
    30-seed archive can populate fully. Never used during normal evolution
    (which sets no override). Foundation code stays immutable.
    """
    import os
    raw = os.environ.get(f"ALPHA_PAIRS_GATE_{name.upper()}")
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def passes_hard_constraints(metrics: Mapping[str, float],
                            archive_corr: float = 0.0,
                            train_metrics: Mapping[str, float] | None = None
                            ) -> tuple[bool, list[str]]:
    """Apply the hard-fail gates. Caller should evaluate val metrics only.

    Gates can be relaxed (but not tightened) per-process via the env
    vars ALPHA_PAIRS_GATE_NET_PNL_MIN, _MDD_FLOOR, _WINRATE_MIN,
    _SIGNAL_STD_MIN, _MAX_CORR, _TRAIN_SHARPE_MIN, _TRAIN_PNL_MIN.

    Train↔val consistency gates (2026-05-16): when train_metrics is
    supplied, reject strategies that don't earn positive risk-adjusted
    returns in-sample. This catches val-overfit strategies that score
    high on val by chance but failed to learn a real signal.
    """
    net_pnl_min = _gate_override("net_pnl_min", GATES["net_pnl_min"])
    mdd_floor = _gate_override("mdd_floor", GATES["mdd_floor"])
    winrate_min = _gate_override("winrate_min", GATES["winrate_min"])
    signal_std_min = _gate_override("signal_std_min", GATES["signal_std_min"])
    max_corr = _gate_override("max_corr", GATES["max_corr"])
    green_min = _gate_override("green_min", GATES["green_min"])
    train_sharpe_min = _gate_override("train_sharpe_min", GATES["train_sharpe_min"])
    train_pnl_min = _gate_override("train_pnl_min", GATES["train_pnl_min"])
    failures: list[str] = []
    if float(metrics["net_pnl_portfolio"]) <= net_pnl_min:
        failures.append(f"net_pnl<={net_pnl_min:.3f} ({metrics['net_pnl_portfolio']:.3f})")
    if float(metrics["max_drawdown"]) <= mdd_floor:
        failures.append(f"mdd<={mdd_floor:.0%}")
    if float(metrics["win_rate_mean_22"]) <= winrate_min:
        failures.append(f"win_rate<={winrate_min:.0f}%")
    if float(metrics.get("green_22", 0.0)) < green_min:
        failures.append(f"green_22<{green_min:.0f} ({metrics.get('green_22', 0):.0f})")
    if float(metrics.get("signal_std_mean", 0.0)) <= signal_std_min:
        failures.append("signal_std<=0")
    if archive_corr >= max_corr:
        failures.append(f"archive_corr>={max_corr:.2f}")
    # Train↔val consistency gates (anti-overfit)
    if train_metrics is not None:
        tr_sh = float(train_metrics.get("sharpe_ruonia", -999.0))
        tr_pn = float(train_metrics.get("net_pnl_portfolio", -999.0))
        if tr_sh < train_sharpe_min:
            failures.append(f"train_sharpe<{train_sharpe_min:.2f} ({tr_sh:.2f})")
        if tr_pn <= train_pnl_min:
            failures.append(f"train_pnl<={train_pnl_min:.2f} ({tr_pn:.2f})")
    return len(failures) == 0, failures


def behavior_coords(metrics: Mapping[str, float], code: str,
                    signals: Mapping[str, dict] | None = None) -> dict[str, float]:
    """Behavioural coordinates for MAP-Elites diversification.

    Primary axes (used by MAP-Elites archive — alpha_pairs_3d.yaml):
      • abs_beta_imoex     — market-neutrality style (|β vs IMOEX|)
      • avg_holding_period — mechanism: avg length of constant-sign signal runs
      • complexity         — code style (LOC + 2·cyclomatic)

    Diagnostic axes (computed but not used for cell binning):
      • turnover, profit_concentration, autocorr_sign
    """
    turnover = float(metrics.get("turnover", 0.0))
    abs_beta = float(abs(metrics.get("beta", 0.0)))

    g = float(metrics.get("green_22", 0.0))
    r = float(metrics.get("red_22", 0.0))
    total = g + r
    profit_conc = float(g / total) if total > 0 else 0.5

    loc = code.count("\n") + 1
    cyclo = sum(code.count(kw) for kw in ("if ", "for ", "while ", "elif ", "and ", "or "))
    complexity = float(loc + 2 * cyclo)
    autocorr = _signal_autocorr(signals) if signals else 0.0
    avg_hold = _avg_holding_period(signals) if signals else 0.0

    return {
        # MAP-Elites primary axes:
        "abs_beta_imoex":     abs_beta,
        "avg_holding_period": avg_hold,
        "complexity":         complexity,
        # Diagnostic (carried through validate.py for analysis):
        "turnover":             turnover,
        "profit_concentration": profit_conc,
        "autocorr_sign":        autocorr,
    }


def _avg_holding_period(signals: Mapping[str, dict]) -> float:
    """Mean length (in days) of constant-sign signal runs across all pairs.

    A pair-trading "position" is a stretch of identical non-zero signal
    values; sign flips and zero-days terminate a run. Returns 0.0 if no
    non-zero signal is ever emitted.

    NaN safety: NumPy не может cast NaN → int напрямую (raises ValueError).
    LLM мутации могут случайно произвести NaN signals (например `signal =
    prediction / std` если std=0). Sanitize NaN → 0 (flat) перед int cast,
    чтобы pipeline возвращал sentinel вместо crash.
    """
    runs: list[int] = []
    for data in signals.values():
        s_raw = np.asarray(data["signal"], dtype=float)
        s = np.nan_to_num(s_raw, nan=0.0, posinf=0.0, neginf=0.0).astype(int)
        n = len(s)
        if n == 0:
            continue
        i = 0
        while i < n:
            if s[i] == 0:
                i += 1
                continue
            sign = s[i]
            j = i + 1
            while j < n and s[j] == sign:
                j += 1
            runs.append(j - i)
            i = j
    return float(np.mean(runs)) if runs else 0.0


def _signal_autocorr(signals: Mapping[str, dict]) -> float:
    vals: list[float] = []
    for data in signals.values():
        s = np.asarray(data["signal"], dtype=float)
        if s.std() == 0 or len(s) < 5:
            continue
        c = float(np.corrcoef(s[:-1], s[1:])[0, 1])
        if np.isfinite(c):
            vals.append(c)
    return float(np.mean(vals)) if vals else 0.0


def _ast_features(code: str) -> tuple[int, int]:
    try:
        tree = ast.parse(code)
    except Exception:
        return 0, 0
    n_params = 0
    n_funcs = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            n_funcs += 1
            n_params += len(node.args.args)
    return n_params, n_funcs
