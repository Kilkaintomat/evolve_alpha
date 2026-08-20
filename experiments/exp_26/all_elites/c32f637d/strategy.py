from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread estimation (high/low proxy)
    # Captures bid-ask spread friction; log-ratio of high/low is a robust proxy
    spread = (np.log(high / low).rolling(5).mean()**2) / (4 * np.log(2))
    liq_penalty = -ZSCORE(spread.clip(0, None))

    # 2. Trend Momentum: 60-day decaying vol-adjusted return
    vol_adj_ret = ret / (TS_STD(ret, 60) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 60)

    # 3. Microstructure: Non-linear VWAP pressure
    # Captures extreme institutional execution biases
    pressure = -SIGNEDPOWER((close / (vwap + 1e-9)) - 1.0, 1.5)

    # 4. Regime-Adaptive Volatility Gate: Parkinson range proxy
    # ZSCORE creates a granular filter for abnormal volatility tail events
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(10).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + ZSCORE(parkinson).clip(0, None))

    # 5. Volatility-weighted blending
    # Dynamically weights components by inverse rolling volatility to stabilize returns
    comp_vol = lambda x: TS_STD(x, 20) + 1e-9
    w1, w2, w3 = 1/comp_vol(trend), 1/comp_vol(liq_penalty), 1/comp_vol(pressure)
    norm = w1 + w2 + w3
    
    raw_signal = ((w1/norm) * ZSCORE(trend) + (w2/norm) * ZSCORE(liq_penalty) + (w3/norm) * ZSCORE(pressure)) * vol_gate

    # Final cross-sectional RANK to maintain stationarity and B2-projection compatibility
    # EMA(5) provides faster signal response than previous EMA(8)
    return RANK(EMA(raw_signal, 5))