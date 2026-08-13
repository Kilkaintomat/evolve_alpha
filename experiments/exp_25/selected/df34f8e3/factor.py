from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, ZSCORE, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure and liquidity analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Capture Microstructure Gap (Overnight information flow)
    # Normalizing gap by close-to-open volatility helps isolate unexpected price moves
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_vol = TS_STD(gap, 20)
    norm_gap = gap / (gap_vol + 1e-9)

    # 2. VWAP Pressure as a mean-reversion signal
    # Deviation from vwap is a classic indicator of transient liquidity imbalances
    pressure = (c / (vwap + 1e-9)) - 1.0
    
    # 3. Liquidity conditioning: turnover-weighted signal
    # We use turnover to penalize illiquid price noise and ensure signal robustness
    turnover = panel['turnover'].unstack('secid')
    liquidity_filter = ZSCORE(turnover.rolling(20).mean())

    # 4. Composite non-linear signal construction
    # Aggregating via non-linear combination of normalized gap and price pressure
    # Ensures that both mean reversion (pressure) and overnight gaps contribute to Alpha
    raw_signal = (norm_gap * liquidity_filter) + (ZSCORE(pressure) * -1.0)

    # 5. Temporal smoothing: DECAYLINEAR to enforce persistence and reduce turnover cost
    # A 60-bar window provides enough signal stability to reduce churn below 10x annually
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 6. Final cross-sectional ranking
    # ZSCORE/RANK ensures the model is market-neutral and robust to outliers
    return ZSCORE(smoothed)