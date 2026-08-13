from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SHIFT, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack to wide frames for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    pc = panel['close'].shift(1).unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # Execution pressure component: price divergence from VWAP
    # Captures intraday exhaustion/liquidity pressure
    exec_pressure = (c - vwap) / (c + 1e-9)

    # Overnight vs Intraday gap anomaly
    # Use rank to normalize the impact of gap signals before summation
    gap = (o / pc) - 1.0
    intraday = (c / o) - 1.0
    gap_signal = RANK(gap - intraday)

    # Beta-neutral residual return
    # Use 20-day window for faster beta adaptation to local market conditions
    beta = REGBETA(ret, mkt_ret, 20)
    alpha_ret = ret - beta.shift(1) * mkt_ret

    # Liquidity impact normalization
    # Use turnover ratio to isolate stock-specific liquidity shocks
    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)

    # Aggregate signals via ZSCORE to maintain balance across components
    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) - ZSCORE(impact_bias) + ZSCORE(gap_signal)

    # Parkinson range volatility as a regime-adaptive noise filter
    # 30-day window provides a balance between responsiveness and stable variance estimate
    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(30).mean()

    # Apply non-linear volatility dampening and linear smoothing
    # Decay window 20 balances signal longevity with necessary churn for responsiveness
    adaptive_signal = raw_signal / (parkinson_vol**0.5 + 1e-9)
    smoothed_signal = DECAYLINEAR(adaptive_signal, 20)

    # Final cross-sectional ranking ensures portfolio parity and eligibility
    return RANK(smoothed_signal)