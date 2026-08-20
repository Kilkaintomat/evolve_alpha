from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; all inputs are trailing by construction
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Residual Momentum: Extract stock-specific return component using 250-bar rolling beta
    # This isolates alpha from market movements as per the primary metric requirement
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure Signal: Relative distance of Close from VWAP
    # Captures liquidity pressure; we smooth over 60 bars to reduce transient noise
    vp_dev = (c - vwap) / (c + 1e-9)
    smoothed_vp = TS_MEAN(vp_dev, 60)

    # 3. Alpha Construction: Combine liquidity pressure with residual momentum
    # Using distinct decay windows to maintain information diversity
    raw_alpha = smoothed_vp * DECAYLINEAR(res_ret, 40)

    # 4. Volatility Filter: Rank-based Parkinson scaling to suppress high-vol churn
    # Parkinson vol over 60 bars to normalize the alpha contribution of noisy assets
    parkinson_vol = (h / (l + 1e-9)).rolling(60).mean()
    vol_filter = RANK(parkinson_vol)
    
    # Final signal is the microstructure-weighted momentum adjusted by inverse volatility
    # This ranking prioritizes consistent, lower-volatility alpha capture
    final_alpha = raw_alpha / (vol_filter + 1e-9)

    # Return ZSCORE to ensure robust cross-sectional ranking
    return ZSCORE(final_alpha)