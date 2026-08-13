from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_CORR, TS_MEAN, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Macro-conditioning: Using USDRUB trend to capture risk-off regimes
    # This provides a structural, non-momentum signal source.
    fx_trend = SIGN(DELTA(usd, 60))

    # 2. Volume-Price Divergence: VWAP vs Close
    # Captures institutional volume pressure that persists beyond the daily close.
    # Volume-weighted signals are less prone to single-tick noise.
    vwap_pressure = (c / (vwap + 1e-9)) - 1

    # 3. Microstructure: Normalized abnormal turnover
    # High relative turnover signals institutional participation; low turnover is ignored.
    avg_v = TS_MEAN(v, 60)
    rel_vol = v / (avg_v + 1e-9)

    # 4. Integrate components: Macro-tilt x Pressure x Volume Intensity
    # Interaction term captures the directional macro bias applied to microstructure signals.
    raw_signal = fx_trend * RANK(vwap_pressure) * RANK(rel_vol)

    # 5. Temporal Smoothing: EMA(30) balance agility vs. turnover.
    # Shorter window allows faster reaction to regime changes, reducing style crowding.
    smoothed_signal = EMA(raw_signal, 30)

    # 6. Final Ranking: Robust cross-sectional signal
    return RANK(smoothed_signal)