from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, REGBETA, EMA, RANK, DELTA, SIGNEDPOWER, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation, ensuring alignment
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Market-Neutral Residual Momentum
    # Increased REGBETA window to 50 for more robust idiosyncratic return estimation
    beta = REGBETA(ret, mkt, 50)
    resid_ret = ret - SHIFT(beta, 1) * mkt
    
    # Increased EMA to 30 to extend information horizon and capture persistent trends
    # SIGNEDPOWER(0.5) dampens extreme outlier influence on momentum
    mom = EMA(SIGNEDPOWER(resid_ret, 0.5), 30)
    
    # 2. Dynamic Short-term Reversal
    # Reduced weight to -0.3 to lower turnover churn while maintaining mean-reversion alpha
    rev = -0.3 * DELTA(ret, 1)
    
    # 3. Component Normalization and Combination
    # ZSCORE ensures stable cross-sectional distribution before combination
    combined_signal = ZSCORE(mom) + ZSCORE(rev)

    # 4. Liquidity-Adjusted Volatility Scaling
    # Smooth the range (h-l) to reduce noise in volatility estimation
    # Scaling by RANK(v) prioritizes liquid, tradable names
    vol_smooth = TS_MEAN(h - l, 5)
    vol_scale = RANK(vol_smooth) / (RANK(v) + 1e-9)

    # 5. Combined Signal with Increased Stability
    # Smoothed with EMA(25) to curb high-frequency churn and autocorrelation
    raw = combined_signal * vol_scale
    factor = EMA(raw, 25)

    # 6. Final Cross-sectional normalization for ranking
    return ZSCORE(factor)