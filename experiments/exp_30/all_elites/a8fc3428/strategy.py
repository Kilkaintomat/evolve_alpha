from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure signal: Overnight reversal and VWAP-based intraday pressure
    # Captures institutional execution decay throughout the trading day
    overnight_ret = (o / SHIFT(c, 1)) - 1
    intraday_ret = (c / o) - 1
    
    # 2. Volume-conditioned alpha
    # Abnormal volume identifies periods of high institutional activity
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 3. Macro-regime conditioning
    # USDRUB trend influence helps modulate signal weight during macro-volatility
    usd_trend = (usdrub / SHIFT(usdrub, 20)) - 1
    
    # Raw alpha: Reversal signal weighted by volume intensity and conditioned on macro trends
    # Inverting the core logic to align with beta-residual performance
    raw_alpha = -1.0 * (overnight_ret + intraday_ret) * abnormal_vol * (1 + usd_trend)
    
    # 4. Long-term smoothing to reduce signal churn
    # Increased window to 120 bars to dampen high turnover and improve fitness
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
    
    # 5. Final cross-sectional normalization
    # Standardizing ensures robust ranking for long-only book construction
    return ZSCORE(smoothed_alpha)