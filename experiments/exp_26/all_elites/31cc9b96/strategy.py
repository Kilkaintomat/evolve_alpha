from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, TS_SUM, TS_CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into frames for cross-sectional operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Normalized VWAP-price divergence
    # Measures intraday mean reversion potential with higher responsiveness
    vwap_pressure = RANK((vw - c) / (c + 1e-9))

    # 2. Volume-based Conviction: Price-volume correlation (60-day)
    # Captures institutional accumulation/distribution patterns via correlation
    pv_corr = TS_CORR(ret, vol, 60)

    # 3. Abnormal Volume: Liquidity shock identification
    # Identifies trading conviction relative to a 60-bar historical baseline
    avg_vol = TS_SUM(vol, 60) / 60
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 4. Composite Alpha generation
    # Combining rank-transformed components to ensure balanced contribution
    # Using rank on abnormal_vol improves stability relative to raw value
    raw_signal = vwap_pressure + RANK(pv_corr) + RANK(abnormal_vol)

    # 5. Smoothing with structural decay (40-day DECAYLINEAR)
    # Longer window reduces churn (turnover_reg constraint) while maintaining trend
    smoothed_signal = DECAYLINEAR(raw_signal, 40)

    # 6. Final cross-sectional ranking
    # Ensuring uniform distribution for the beta-neutral book projection
    return RANK(smoothed_signal)