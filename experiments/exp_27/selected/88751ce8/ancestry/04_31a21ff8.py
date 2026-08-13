from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Amihud Liquidity: Capture price impact per unit of ruble turnover
    # Use 60-bar lookback to stabilize the denominator against microstructure noise
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    
    # 2. Institutional Flow Interaction: Multi-scale volume-weighted drift
    # 5-day drift captures immediate reaction, 60-day drift provides the trend base
    vol_ma_60 = TS_MEAN(vol, 60)
    volume_weight = vol / (vol_ma_60 + 1e-9)
    
    # Capture short-term drift and long-term trend intensity 
    short_drift = TS_SUM(ret * volume_weight, 5)
    long_drift = TS_SUM(ret * volume_weight, 60)
    
    # 3. Composite interaction: Combine drift signals scaled by liquidity impact
    # Dividing by amihud dampens the signal for illiquid/high-impact assets
    # Directing toward trend continuation in institutional flow
    raw_signal = (short_drift + 0.5 * long_drift) / (amihud + 1e-9)
    
    # 4. Temporal Decay: 90-bar DECAYLINEAR to enforce lower churn and persistence
    # Longer lookback addresses the high turnover penalty observed in parent metrics
    smoothed = DECAYLINEAR(raw_signal, 90)
    
    # Final cross-sectional ranking provides a stable input for beta-neutral projection
    # RANK ensures robustness in the beta-neutral book construction
    return RANK(smoothed)