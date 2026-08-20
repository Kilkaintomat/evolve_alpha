from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)

    # 1. Improved Momentum: 60-day price change, ranked volume to avoid scale outliers
    # Using rank ensures that volume does not skew momentum magnitude across names
    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(vol) + 1e-6)

    # 2. Liquidity Anomaly: Volume relative to trend
    # Captures short-term demand shocks using stable rank-based metrics
    vol_anomaly = RANK(vol) / EMA(RANK(vol), 60)

    # 3. Robust Risk Filter: Parkinson Volatility, Z-scored for cross-sectional invariance
    # ZSCORE ensures risk penalty is balanced against conviction-based signals
    parkinson_vol = ZSCORE(np.log(h / l)**2)

    # 4. Overnight Gap: Sentiment signal
    gap = (o / SHIFT(c, 1)) - 1.0

    # 5. Multiplicative Signal Interaction
    # RANKing before interaction ensures the product remains bounded cross-sectionally
    interaction = RANK(mom) * RANK(vol_anomaly)

    # 6. Composite signal: Combine interaction with gap and subtract risk-penalty
    # Reduced EMA window to 10 to improve responsiveness and reduce turnover persistence
    raw_signal = interaction + RANK(gap) - parkinson_vol
    
    return EMA(raw_signal, 10)