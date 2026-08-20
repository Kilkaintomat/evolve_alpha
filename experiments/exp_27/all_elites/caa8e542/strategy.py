from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure: Gap-Response mechanism (overnight returns)
    # Captures overnight institutional rebalancing; normalized by previous close
    gap = (o / prev_c) - 1

    # 2. Amihud Liquidity: Capture price impact per unit of ruble turnover
    # Expanded lookback to 60 bars to stabilize the denominator against microstructure noise
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    
    # 3. Institutional Flow: Signed volume-weighted return
    # Replaced simple CORR with volume-weighted return to isolate directional institutional drift
    vol_ma = TS_MEAN(vol, 20)
    vol_diff = vol - vol_ma
    flow = TS_SUM(ret * vol_diff, 20)
    
    # 4. Composite interaction: Gap signal scaled by liquidity impact and institutional flow
    # The division by amihud dampens the signal for illiquid/high-impact assets
    raw_signal = (gap * flow) / (amihud + 1e-9)
    
    # 5. Temporal Decay: 60-bar DECAYLINEAR to enforce lower churn and persistence
    # Longer lookback addresses the high turnover penalty observed in parent metrics
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # Final cross-sectional ranking provides a stable input for beta-neutral projection
    # RANK ensures robustness in the beta-neutral book construction
    return RANK(smoothed)