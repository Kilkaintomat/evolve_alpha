from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    # Use unstack to align data per security
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure: Overnight gap signal
    # Capture overnight information drift, normalized via cross-sectional rank to filter outliers
    gap = RANK((o / prev_c) - 1)

    # 2. Robust Amihud Liquidity: Capture price impact per unit of ruble turnover
    # Expanded lookback to 60 bars to stabilize the denominator and match liquidity regimes
    amihud = RANK((ret.abs() / (val + 1e-6)).rolling(60).mean())
    
    # 3. Institutional Flow: 20-day return-volume correlation
    # Captures participation bias; ranked to ensure stability in the composite signal
    flow = RANK(CORR(ret, vol, 20))
    
    # 4. Composite interaction: Combine gap, flow, and liquidity components
    # Use rank-based logic to maintain cross-sectional consistency without outlier explosion
    # The inverse of amihud rank acts as a liquidity gate for the signal
    raw_signal = (gap * flow) / (amihud + 0.1)
    
    # 5. Temporal Decay: Increased to 60-bar DECAYLINEAR to enforce low churn
    # This forces persistence and significantly reduces turnover costs
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # Final cross-sectional ranking provides a mature input for beta-neutral projection
    # RANK ensures the signal is robust and well-distributed for the B2 book
    return RANK(smoothed)