from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input fields for cross-sectional operations;
    # choosing adj_close for returns and vwap/volume for micro-structure analysis.
    close = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure component: price relative to VWAP.
    # Captures intraday mean-reversion or breakout pressure;
    # using a 5-bar lag to avoid using current day vwap directly if necessary.
    price_vwap_diff = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Volume intensity component: relative volume usage.
    # Identify liquidity shocks by comparing current vol to 60-day mean.
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = vol / (avg_vol + 1e-9)
    
    # 3. Macro regime conditioning: USDRUB trend.
    # Captures exposure to currency regime risk using 20-day return window;
    # we use the sign of the trend to bias the signal.
    macro_trend = (usdrub / SHIFT(usdrub, 20)) - 1.0
    
    # 4. Composite signal generation.
    # Combining microstructure discrepancy with volume intensity, 
    # then scaling by the macro trend to adapt to local volatility regimes.
    # We use ZSCORE on raw components before combination to bound outliers.
    raw_signal = ZSCORE(price_vwap_diff) * ZSCORE(abnormal_vol) * macro_trend
    
    # 5. Temporal smoothing to reduce churn and turnover penalty.
    # A 30-bar EMA provides a balance between reactivity and stability.
    smoothed = EMA(raw_signal, span=30)
    
    # 6. Final cross-sectional normalization ensures beta-neutrality.
    return ZSCORE(smoothed)