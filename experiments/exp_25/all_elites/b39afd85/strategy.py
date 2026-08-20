from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, SHIFT, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: VWAP divergence conditioned by relative liquidity
    # Dividing pressure by volume ratio prevents illiquid noise from dominating
    pressure = (close / (vwap + 1e-9)) - 1.0
    liquidity = TS_MEAN(volume, 60)
    cond_pressure = pressure * (liquidity / (volume + 1e-9))
    
    # 2. Risk-adjusted Momentum: Return divided by rolling volatility
    # Focuses on persistence while penalizing noisy high-vol movements
    vol_adj_mom = ret / (TS_STD(ret, 20) + 1e-9)
    momentum = DECAYLINEAR(vol_adj_mom, 20)
    
    # 3. Macro-conditioning: Continuous regime filter using tanh
    # Smoother than np.sign, prevents abrupt factor flipping
    macro_trend = usdrub - SHIFT(usdrub, 60)
    regime_filter = np.tanh(macro_trend / (TS_STD(usdrub, 60) + 1e-9))
    
    # 4. Composite signal combining microstructure and volatility-adjusted momentum
    # Multiplied by the continuous regime filter
    raw_signal = (cond_pressure + 0.5 * momentum) * regime_filter
    
    # 5. Smoothing via DECAYLINEAR to reduce churn and target target < 10 turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # 6. Final RANK for cross-sectional stability
    return RANK(smoothed_signal)