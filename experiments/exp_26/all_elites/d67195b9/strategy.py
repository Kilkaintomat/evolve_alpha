from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core datasets
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Overnight Gap vs Intraday Reversal
    # Capture microstructure inefficiency via the overnight gap component
    overnight = (o - prev_c) / (prev_c + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    gap_anomaly = ZSCORE(overnight - intraday)

    # 2. Parkinson-based Volatility Penalty
    # Use high/low spread to identify erratic price behavior (path quality constraint)
    parkinson_vol = (np.log(h / (l + 1e-9)))**2 / (4 * np.log(2))
    vol_penalty = RANK(EMA(parkinson_vol, 20))

    # 3. Microstructure: Normalized VWAP/Close ratio
    vwap = panel['vwap'].unstack('secid')
    vwap_pressure = RANK(c / (vwap + 1e-9) - 1.0)

    # 4. Composite Factor Synthesis
    # Combine microstructure signals and penalize volatility to improve martin_recency
    raw_factor = gap_anomaly - (0.5 * vol_penalty) + (0.3 * vwap_pressure)

    # 5. Heavy Smoothing for turnover reduction
    # Increased to 60 days to push turnover below the regularizer threshold
    smoothed_factor = EMA(raw_factor, 60)

    # Final return normalized cross-sectionally
    return RANK(smoothed_factor)