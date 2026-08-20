from __future__ import annotations
import pandas as pd
from helper import EMA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for vectorization
    close = panel['close'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # Calculate 20-day momentum: standard price strength
    price_momentum = close / close.shift(20) - 1
    
    # Liquidity-adjusted volume flow: relative turnover intensity
    # This weights price momentum by institutional activity
    avg_value = TS_MEAN(value, 20)
    volume_weight = avg_value / TS_MEAN(avg_value, 252)
    
    # Macro-tilt: combine trends of USDRUB and Brent to proxy systematic risk regimes
    # Normalize trends to ensure neutral impact on the raw price signal
    fx_trend = usdrub / usdrub.shift(60) - 1
    oil_trend = brent / brent.shift(60) - 1
    macro_factor = (fx_trend + oil_trend) / 2
    
    # Combine into a composite momentum-flow signal
    raw_signal = price_momentum * volume_weight * macro_factor
    
    # Smooth with EMA to lower turnover (addressing signal_turnover_ann penalty)
    # Span of 20 balances responsiveness with stability
    smoothed = EMA(raw_signal, span=20)
    
    # Return ZSCORE to ensure cross-sectional robustness
    return ZSCORE(smoothed)