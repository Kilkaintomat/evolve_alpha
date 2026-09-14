from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, REGBETA, EMA, RANK, DELTA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Market-Neutral Residual
    # Increased REGBETA window to 50 to stabilize beta estimation and minimize residual noise
    beta = REGBETA(ret, mkt, 50)
    resid_ret = ret - SHIFT(beta, 1) * mkt
    
    # 2. Trend Persistence Component
    # Reduced EMA window to 5 to prioritize recent price action and improve agility
    mom = EMA(resid_ret, 5)

    # 3. Dynamic Short-term Reversal Component
    # Dynamically scale by 10-bar volatility to adjust reversion strength based on regime
    volatility = TS_STD(ret, 10)
    reversal = -0.5 * DELTA(ret, 1) * RANK(volatility)

    # 4. Robust Liquidity-Aware Scaling
    # Changed from division to multiplication to avoid suppressing high-liquidity assets
    vol_scale = RANK(h - l) * RANK(turnover)

    # 5. Combine momentum, reversal, and volatility scaling
    raw = (mom + reversal) * vol_scale

    # 6. Agility-Focused Smoothing
    # Reduced final smoothing EMA to 10 bars to lower autocorrelation and improve responsiveness
    factor = EMA(raw, 10)

    # 7. Cross-sectional normalization
    # ZSCORE stabilizes the factor distribution for consistent ranking
    return ZSCORE(factor)