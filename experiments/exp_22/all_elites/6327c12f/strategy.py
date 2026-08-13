from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack liquid assets: close price and market return
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Ratio of Low to Close captures daily downside pressure
    ratio = lo / c
    
    # Volume-weighted signal to ensure price movements have institutional backing
    # Using volume as a weight for the ratio
    vol_weighted_ratio = ratio * (v / v.rolling(60).median())
    
    # Apply decay to smooth the signal and reduce turnover
    # 40-day window selected based on decay horizon insights
    smoothed_signal = DECAYLINEAR(vol_weighted_ratio, 40)
    
    # Residualize against market returns to isolate idiosyncratic skill
    beta = REGBETA(smoothed_signal, mkt, 250)
    residual = smoothed_signal - (beta * mkt)
    
    # Return the cross-sectionally ranked and scaled signal
    return ZSCORE(residual)