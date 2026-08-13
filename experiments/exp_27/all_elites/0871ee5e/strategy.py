from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core primitives for processing
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Intraday price pressure relative to institutional VWAP
    # Measures institutional execution imbalances which often revert
    pressure = (close - vwap) / (close + 1e-9)

    # 2. Flow Signal: Persistent volume-price interaction
    # Captures institutional accumulation/distribution phases via 20-bar correlation
    flow = CORR(ret, val, 20)

    # 3. Macro Regime Filter: Sign of USDRUB trend (60-bar)
    # Conditioning alpha on the FX trend improves sign persistence in diverse regimes
    # Using .shift(1) to ensure macro context is past-only
    usdrub_trend = np.sign(usdrub - usdrub.shift(60))

    # 4. Composite Construction
    # Combined signal filtered by macro context for directional stability
    raw_signal = (pressure + flow) * usdrub_trend

    # 5. Temporal Smoothing (DECAYLINEAR)
    # Smoothed over 40 bars to lower signal turnover and align with T+1 execution
    smoothed = DECAYLINEAR(raw_signal, 40)

    # 6. Cross-sectional Normalization
    # Standardizes values for the beta-neutral book construction and prevents outliers
    return ZSCORE(RANK(smoothed))