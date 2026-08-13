from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: VWAP divergence with Amihud-style liquidity conditioning
    # Dividing pressure by volume ensures signal intensity is proportional to transaction effort
    pressure = (close / (vwap + 1e-9)) - 1.0
    liquidity = TS_MEAN(volume, 60)
    cond_pressure = pressure * (liquidity / (volume + 1e-9))
    
    # 2. Additive Momentum: Cumulative return component to drive directional prediction
    # Acts as a trend-following anchor to counter the pure mean-reversion pressure
    momentum = DECAYLINEAR(ret, 20)
    
    # 3. Macro-conditioning: Non-linear regime filter using SIGN of USDRUB trend
    # SIGN function captures regime directionality without amplifying outlier macro volatility
    macro_trend = usdrub - SHIFT(usdrub, 60)
    regime_filter = np.sign(macro_trend)
    
    # 4. Composite signal combining microstructure and directional momentum
    # Multiplied by the regime filter to adjust strategy based on FX stress levels
    raw_signal = (cond_pressure + 0.5 * momentum) * regime_filter
    
    # 5. Smoothing via DECAYLINEAR to reduce churn and improve stability
    # 60-bar window targets significant reduction in annual turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # 6. Final RANK cross-sectional transformation for a stable alpha factor
    # Normalization ensures the factor remains within predictable bounds for book ranking
    return RANK(smoothed_signal)