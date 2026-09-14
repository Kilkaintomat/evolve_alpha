from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, REGBETA, EMA, RANK, DELTA, SIGNEDPOWER, TS_STD, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives, aligned by secid
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Market-Neutral Residual Momentum
    # Using 30-bar beta to balance responsiveness and stability
    beta = REGBETA(ret, mkt, 30)
    resid_ret = ret - SHIFT(beta, 1) * mkt
    
    # Capture non-linear trend persistence using SIGNEDPOWER to dampen outlier influence.
    # EMA(30) provides a stable base trend signal.
    mom = EMA(SIGNEDPOWER(resid_ret, 0.5), 30)
    
    # 2. Dual-Horizon Volatility-Adaptive Short-term Reversal
    # Combining short-term (1-bar) and medium-term (5-bar) reversals for robustness.
    vol_norm = 1 / (TS_STD(ret, 20) + 1e-9)
    rev_short = -0.4 * DELTA(ret, 1) * vol_norm
    rev_long = -0.2 * DELTA(ret, 5) * vol_norm
    rev = rev_short + rev_long
    
    # 3. Component Normalization and Combination
    # Balanced weighting to stabilize the combined signal against high-volatility noise.
    combined_signal = 0.5 * ZSCORE(mom) + 0.5 * ZSCORE(rev)

    # 4. Liquidity-Adjusted Volatility Scaling
    # Smoothed volume proxy (EMA 10) to improve scaling stability.
    vol_scale = RANK(h - l) / (RANK(EMA(turnover, 10)) + 1e-9)

    # 5. Agility-Focused Smoothing
    # Reduced EMA to 5 to prioritize freshness relative to 2-bar execution.
    raw = combined_signal * vol_scale
    factor = EMA(raw, 5)

    # 6. Final Cross-sectional Scaling
    # SCALE replaces RANK to preserve relative intensities and reduce churn.
    return SCALE(factor)