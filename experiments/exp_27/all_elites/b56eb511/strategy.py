from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure: Gap-Response mechanism (overnight returns)
    # Institutional rebalancing often manifests as overnight gaps; capture this signal
    gap = (o / prev_c) - 1

    # 2. Amihud Liquidity: Capture price impact per unit of ruble turnover
    # This is a more robust liquidity measure than pure volume for price impact
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).mean()
    
    # 3. Institutional Flow: 15-day return-volume correlation is more reactive
    # Shortened window reduces lag and identifies current institutional drift
    flow = CORR(ret, vol, 15)
    
    # 4. Composite interaction: Gap signal scaled by liquidity impact and institutional flow
    # Interacting these dimensions isolates signal from noise
    raw_signal = (gap * flow) / (amihud + 1e-9)
    
    # 5. Temporal Decay: 25-bar DECAYLINEAR reduces autocorrelation/churn
    # Balances signal persistence with the need for responsiveness to idiosyncratic returns
    smoothed = DECAYLINEAR(raw_signal, 25)
    
    # Final cross-sectional ranking provides stable inputs for beta-neutral projection
    # RANK is preferred over ZSCORE/RANK combination to keep the signal simple and robust
    return RANK(smoothed)