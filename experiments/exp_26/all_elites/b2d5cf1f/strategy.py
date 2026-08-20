from __future__ import annotations
import pandas as pd
from helper import SLOPE_T, DELTA, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Trend component: Speed of price change over 30 days to capture structural diffusion
    # Normalized by price to maintain unit-neutrality across assets
    trend = SLOPE_T(c, 30) / c
    
    # Microstructure: VWAP pressure adjusted by relative volume to capture liquidity friction
    # Using volume weighting ensures we only prioritize moves driven by meaningful participant activity
    vwap_pressure = ((c / vwap) - 1.0) * (vol / vol.rolling(20).mean())
    
    # Reversal component: 1-day return for fast mean reversion
    reversal = DELTA(c, 1) / c
    
    # Combine mechanisms using adaptive weights
    # Trend (persistence), VWAP pressure (liquidity bias), and Reversal (mean reversion)
    factor = trend - (0.4 * vwap_pressure) - (0.3 * reversal)
    
    # Volatility scaling: Normalize the raw signal by trailing 20-day volatility
    # This dampens signals during high-risk regimes which often cause drawdowns
    vol_scale = TS_STD(ret, 20)
    factor = factor / vol_scale.replace(0, 1)
    
    # Smoothing: EMA-based decay to improve the Martin Ratio and reduce signal turnover
    # An alpha of 0.1 (approx 20-period span) stabilizes the factor against noise
    return EMA(factor, span=20)