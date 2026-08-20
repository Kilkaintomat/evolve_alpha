from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data fields
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Institutional flow proxy: relative deviation of closing price from VWAP
    # This captures potential distribution or accumulation phases.
    flow = (c - vw) / c
    
    # Relative volume: current volume divided by 60d average
    # Used to weight the importance of the flow signal based on liquidity.
    rel_vol = v / TS_MEAN(v, 60)
    
    # Price-volume interplay: divergence scaled by relative volume
    pv_divergence = RANK(flow * rel_vol)
    
    # Macro-conditioning: scale factor by correlation between stock price and USDRUB
    # This captures sensitivity to FX volatility regimes prevalent in MOEX.
    macro_weight = TS_CORR(c, usdrub, 40)
    
    # Combine the signals and apply aggressive smoothing to reduce turnover.
    # Using 63 bars (approx 3 months) to capture structural trends over noise.
    raw_signal = pv_divergence * macro_weight
    
    # Normalize cross-sectionally and apply decay for persistence.
    # DECAYLINEAR helps reduce the signal churn penalty identified in the insights.
    return DECAYLINEAR(ZSCORE(raw_signal), 63)