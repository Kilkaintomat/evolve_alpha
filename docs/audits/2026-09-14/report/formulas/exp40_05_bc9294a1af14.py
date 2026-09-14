from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, REGBETA, EMA, RANK, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation
    # Using adj_close-derived returns and raw pricing for volatility context
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Market-Neutral Residual Momentum
    # Increased REGBETA window to 60 bars to capture more stable beta regimes,
    # reducing high-frequency noise in the residual return.
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - SHIFT(beta, 1) * mkt
    
    # 2. Trend Persistence and Reversal
    # Increased EMA window to 12 to better align with the 2-bar execution horizon
    # and reduce sensitivity to noise.
    mom = EMA(resid_ret, 12)
    
    # Fast mean-reversion component to dampen momentum overshoots.
    # Kept constant at -0.5 for now to maintain reversal strength.
    rev = -0.5 * DELTA(ret, 1)
    combined_signal = mom + rev

    # 3. Robust Liquidity-Adjusted Volatility Scaling
    # Switched to value (ruble turnover) for more accurate liquidity normalization.
    # Using RANK ensures cross-sectional stability across the liquid universe.
    vol_scale = RANK(h - l) / RANK(value + 1e-9)

    # 4. Combine signals and apply scaling
    raw = combined_signal * vol_scale

    # 5. Faster Decay for Reduced Autocorrelation
    # Increased DECAYLINEAR to 20 to significantly lower turnover and improve signal agility
    # while reducing the churn penalty identified in the lineage metrics.
    factor = DECAYLINEAR(raw, 20)

    # 6. Cross-sectional normalization
    # ZSCORE facilitates consistent cross-sectional ranking.
    return ZSCORE(factor)