from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE, RANK, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Use a decay-weighted beta estimation to adapt to shifting market regimes
    # 250-bar decay provides long-term stability with sensitivity to recent changes
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Replace simple vwap divergence with a volume-weighted price-return correlation proxy
    # This targets structural liquidity persistence rather than temporary price noise
    price_ret = (close / close.shift(1)) - 1
    vol_weighted_corr = CORR(price_ret, vol, 40)
    
    # Compute raw alpha as a rank-based contrast between return and liquidity pressure
    # Using rank subtraction enforces a robust distribution and dampens extreme outliers
    alpha_raw = RANK(resi_ret) - RANK(vol_weighted_corr)
    
    # Apply a long DECAYLINEAR window to lock in positions and drastically reduce churn
    # This addresses the turnover regularizer penalty noted in the historical metrics
    smoothed_signal = DECAYLINEAR(alpha_raw, 150)
    
    # Final cross-sectional ranking to ensure neutrality and stable book exposure
    return ZSCORE(smoothed_signal)