from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SLOPE_T, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Idiosyncratic return (beta-neutral) using 90-bar lookback.
    # Using standard rolling beta estimation to isolate firm-specific momentum.
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Macro-conditioned tilt based on 60-day USDRUB trend.
    # Captures regime-dependent performance where FX trends impact equity risk premiums.
    usdrub_trend = (usdrub / usdrub.shift(60) - 1.0).fillna(0)
    macro_tilt = np.sign(usdrub_trend)
    
    # 3. Liquidity impact normalization using turnover ratio for consistency.
    # Ensures the factor is not skewed by volume spikes in low-float stocks.
    avg_turnover = EMA(turnover, 120)
    liq_adj = turnover / (avg_turnover + 1e-12)
    
    # 4. Trend-to-volatility ratio (SLOPE/STD) as a path-quality filter.
    # Identifies high-conviction, stable trends, filtering out erratic price jumps.
    trend_conviction = SLOPE_T(resid_ret, 60) / (TS_STD(resid_ret, 60) + 1e-12)
    
    # 5. Combine components with macro-multiplier and liquidity-scaling.
    # Macro-tilt scales the intensity of the momentum signal according to the FX regime.
    raw_signal = resid_ret * liq_adj * trend_conviction * macro_tilt
    
    # 6. Smooth with a 250-bar EMA to enforce a slow-moving, persistent structure.
    # This aligns the factor tempo with the target turnover cap of 10x.
    smoothed_signal = EMA(raw_signal, 250)
    
    # 7. Final ZSCORE normalization for stable book construction.
    return ZSCORE(smoothed_signal)