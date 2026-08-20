from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, TS_STD, CORR, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for vectorized cross-sectional processing
    close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Decomposition of returns with microstructure focus
    c_prev = close.shift(1)
    overnight = np.log(open_px / c_prev)
    intraday = np.log(close / open_px)
    
    # 2. Path quality: R-squared of price as a trend-strength indicator
    # Filters out chop, ensuring the alpha is generated from reliable price drifts
    trend_strength = RSQUARE_T(close, 30)
    
    # 3. Microstructure Conviction: Volume-Price Correlation
    price_ret = close / c_prev - 1.0
    conviction = CORR(price_ret, volume, 40)
    
    # 4. Parkinson Volatility: Range-based proxy for regime-dampening
    # More robust than STD, uses high/low to identify vol regimes
    log_range_sq = (np.log(high / (low + 1e-9)))**2
    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))
    
    # 5. Composite Alpha construction: Nonlinear combination
    # Applying trend strength to the interaction of overnight gaps and intraday flow
    raw_alpha = (ZSCORE(overnight) + ZSCORE(intraday)) * ZSCORE(conviction) * trend_strength
    
    # 6. Apply faster decay to improve responsiveness to IC decay issues
    # DECAYLINEAR(10) instead of 20 to reduce lagging behind the market
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # 7. Final cross-sectional normalization with Parkinson vol adjust
    # Ensure the alpha is normalized and scaled by the local volatility environment
    return ZSCORE(smoothed_alpha / (parkinson_vol + 1e-6))