"""Cost-aware signal scoring helpers for strategy objectives.

This module is part of the fixed foundation. Candidate strategies may decide
which objective to optimize, but signal lag and commission accounting should
come from here instead of ad hoc objective code.
"""
from __future__ import annotations

from typing import Iterable

import numpy as np

from foundation.annualization import ANNUAL_BARS

# «Дней» = баров рабочего горизонта: 252 в дневном контуре, ALPHA_ANNUAL_BARS в часовом.
ANNUAL_DAYS = int(ANNUAL_BARS)
DEFAULT_COMMISSION_BPS = 3.0


def normalized_signal(signal: Iterable[float]) -> np.ndarray:
    """Return a clean integer signal constrained to {-1, 0, 1}."""
    sig = np.asarray(signal, dtype=float)
    sig = np.nan_to_num(sig, nan=0.0, posinf=0.0, neginf=0.0)
    return np.clip(sig, -1.0, 1.0).astype(int)


def lagged_signal(signal: Iterable[float]) -> np.ndarray:
    """Return the executable signal_prev series used by objective scoring."""
    sig = normalized_signal(signal)
    if sig.size == 0:
        return sig.astype(float)
    return np.concatenate([[0.0], sig[:-1].astype(float)])


def cost_aware_lagged_factors(
    signal: Iterable[float],
    pair_return: Iterable[float],
    *,
    commission_bps: float = DEFAULT_COMMISSION_BPS,
) -> np.ndarray:
    """Return daily multiplicative factors using signal_prev and commission.

    The return convention preserves the existing evolve-strategies pair-return
    approximation (`1 + signal_prev * ret_pair`) while making the execution
    lag and 3 bps cost explicit. Commission is charged per unit of |Δsignal|:
    entry/exit (0↔±1) pays one commission, a direct flip (±1↔∓1) pays two
    (close + open), matching the per-pair `|amount_change| × price × bps`
    accounting used by the production backtest (cash_manager.calculate_commission).
    """
    sig = normalized_signal(signal)
    ret = np.asarray(pair_return, dtype=float)
    ret = np.nan_to_num(ret, nan=0.0, posinf=0.0, neginf=0.0)
    n = min(sig.size, ret.size)
    if n == 0:
        return np.asarray([], dtype=float)

    sig = sig[:n]
    ret = ret[:n]
    sig_lag = lagged_signal(sig)
    factors = 1.0 + sig_lag * ret

    commission = float(commission_bps) / 10000.0
    if commission > 0.0:
        # |sig - sig_lag| ∈ {0, 1, 2}: a flip ±1↔∓1 produces 2 (close+open).
        units = np.abs(sig.astype(float) - sig_lag)
        factors *= (1.0 - commission) ** units
    return factors.astype(float)


def cost_aware_lagged_returns(
    signal: Iterable[float],
    pair_return: Iterable[float],
    *,
    commission_bps: float = DEFAULT_COMMISSION_BPS,
) -> np.ndarray:
    """Return simple daily strategy returns after lag and commission."""
    return cost_aware_lagged_factors(
        signal, pair_return, commission_bps=commission_bps
    ) - 1.0


def cost_aware_lagged_path(
    signal: Iterable[float],
    pair_return: Iterable[float],
    *,
    commission_bps: float = DEFAULT_COMMISSION_BPS,
) -> np.ndarray:
    """Return cumulative objective path after lag and commission."""
    factors = cost_aware_lagged_factors(
        signal, pair_return, commission_bps=commission_bps
    )
    if factors.size == 0:
        return factors
    return np.cumprod(factors)


def cost_aware_lagged_ratio_factors(
    signal: Iterable[float],
    ratio: Iterable[float],
    *,
    commission_bps: float = DEFAULT_COMMISSION_BPS,
) -> np.ndarray:
    """Return Paris Alpha pair-level factors from a price ratio series."""
    sig = normalized_signal(signal)
    ratio_arr = np.asarray(ratio, dtype=float)
    ratio_arr = np.nan_to_num(ratio_arr, nan=np.nan, posinf=np.nan, neginf=np.nan)
    n = min(sig.size, ratio_arr.size)
    if n == 0:
        return np.asarray([], dtype=float)

    sig = sig[:n]
    ratio_arr = ratio_arr[:n]
    sig_lag = lagged_signal(sig)
    factors = np.ones(n, dtype=float)
    ratio_prev = np.concatenate([[np.nan], ratio_arr[:-1]])

    valid = np.isfinite(ratio_arr) & np.isfinite(ratio_prev) & (ratio_prev != 0.0)
    long_mask = valid & (sig_lag > 0.0)
    short_mask = valid & (sig_lag < 0.0) & (ratio_arr != 0.0)
    factors[long_mask] = ratio_arr[long_mask] / ratio_prev[long_mask]
    factors[short_mask] = ratio_prev[short_mask] / ratio_arr[short_mask]

    commission = float(commission_bps) / 10000.0
    if commission > 0.0:
        # |sig - sig_lag| ∈ {0,1,2}: flip = 2 trades (close + open).
        units = np.abs(sig.astype(float) - sig_lag)
        factors *= (1.0 - commission) ** units
    return factors


def cost_aware_lagged_ratio_path(
    signal: Iterable[float],
    ratio: Iterable[float],
    *,
    commission_bps: float = DEFAULT_COMMISSION_BPS,
) -> np.ndarray:
    """Return cumulative Paris Alpha pair-level path from a ratio series."""
    factors = cost_aware_lagged_ratio_factors(
        signal, ratio, commission_bps=commission_bps
    )
    if factors.size == 0:
        return factors
    return np.cumprod(factors)


_MDD_FLOOR = 0.01    # sub-1% drawdown treated as cash-like: floor it so Calmar can't explode
_CALMAR_CAP = 50.0   # generous cap; only bites pathological near-monotone (quasi-cash) paths


def calmar_from_path(path: Iterable[float], *, annual_days: int = ANNUAL_DAYS) -> float:
    """Return Calmar ratio for a cumulative path, with stable sentinels."""
    arr = np.asarray(path, dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size < 5:
        return 0.0
    final = float(arr[-1])
    if final <= 0.0:
        return -10.0
    cagr = final ** (float(annual_days) / float(arr.size)) - 1.0
    peak = np.maximum.accumulate(np.r_[1.0, arr])[1:]
    drawdown = (arr - peak) / peak
    max_drawdown = float(drawdown.min())
    # A sub-1% max drawdown is a near-cash / quasi-monotone path; the old 1e-9 guard
    # let its Calmar explode unbounded and dominate any ranking (the exp35/36 micro-DD
    # degeneration). Floor the drawdown magnitude and clip the ratio so such a book
    # cannot outrank a genuine factor by orders of magnitude (2026-07-23).
    mdd_mag = max(abs(max_drawdown), _MDD_FLOOR)
    return float(np.clip(cagr / mdd_mag, -_CALMAR_CAP, _CALMAR_CAP))


def sharpe_from_returns(
    returns: Iterable[float],
    *,
    risk_free: Iterable[float] | None = None,
    annual_days: int = ANNUAL_DAYS,
) -> float:
    """Return annualized Sharpe for simple returns."""
    ret = np.asarray(returns, dtype=float)
    ret = np.nan_to_num(ret, nan=0.0, posinf=0.0, neginf=0.0)
    if risk_free is not None:
        rf = np.asarray(risk_free, dtype=float)
        rf = np.nan_to_num(rf, nan=0.0, posinf=0.0, neginf=0.0)
        n = min(ret.size, rf.size)
        ret = ret[:n] - rf[:n]
    if ret.size < 2 or float(ret.std()) < 1e-9:
        return -10.0
    return float(ret.mean() / ret.std() * np.sqrt(float(annual_days)))
