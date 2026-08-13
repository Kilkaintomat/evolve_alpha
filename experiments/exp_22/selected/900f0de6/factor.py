from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant series to perform cross-sectional calculations per index-secid
    h = panel['high'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Structural Momentum Signal using recency to high prices
    # IMAX counts days since the high, normalized to [0,1] for cross-sectional ranking
    # 30-day window keeps it responsive to medium-term price trends
    trend = IMAX(h, 30) / 30.0

    # 2. Microstructure Signal: VWAP/Close ratio captures intraday execution inefficiency
    # This deviation proxy helps identify stocks undergoing accumulation or distribution
    pressure = (vw / c.replace(0.0, np.nan)) - 1.0

    # 3. Liquidity Conviction: Abnormal volume identifies high-conviction moves
    # We weight the signal by how much volume deviates from its 60-day norm
    v_conv = vol / TS_MEAN(vol, 60).replace(0.0, np.nan)

    # 4. Volatility Normalization: Inverse 20-day volatility scaling
    # This dampens the signal intensity for inherently high-vol (noisy) stocks
    vol_norm = 1.0 / (TS_STD(ret, 20) + 1e-9)

    # 5. Composite Alpha Construction
    # Combine trend and microstructure signals, scaled by liquidity and risk-normalization
    raw_signal = (RANK(trend) - RANK(pressure)) * RANK(v_conv) * RANK(vol_norm)

    # 6. Apply temporal smoothing to improve stationarity and reduce turnover costs
    # Increased EMA window to 40 days to reduce signal churn as suggested by lineage insights
    # This directly addresses the high turnover regularizer penalty
    return EMA(raw_signal, 40)