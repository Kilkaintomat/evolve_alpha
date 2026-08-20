from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into (begin x secid) for vector operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # Exogenous macro context

    # 1. Microstructure signal: VWAP-relative price pressure
    # Measures if the close is higher than the volume-weighted average price (positive pressure)
    pressure = (c - vwap) / (vwap + 1e-9)

    # 2. Conviction signal: Abnormal volume ratio
    # Higher volume relative to 60-day history confirms the price action
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 3. Regime signal: 60-day USDRUB trend direction
    # Captures macro-regime sensitivity for momentum persistence
    usd_trend = (usdrub - usdrub.shift(60))
    usd_sign = (usd_trend > 0).astype(float) * 2.0 - 1.0

    # 4. Synthesize Factor
    # Combine pressure with conviction and macro-regime filtering
    raw_signal = pressure * abnormal_vol * usd_sign

    # 5. Cross-sectional ranking and smoothing
    # Rank ensures cross-sectional ordering; DECAYLINEAR stabilizes the signal against high-frequency flip-flopping
    ranked_signal = RANK(raw_signal)
    return DECAYLINEAR(ranked_signal, 20)