from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, SCALE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Capture information diffusion, scaled by relative volume
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 3. New Mechanism: Cross-sectional lead-lag to capture response to macro shocks
    # Measures how much a stock reacts to the previous day's market move
    beta_lead = REGBETA(ret, mkt.shift(1), 20)
    lead_lag = beta_lead * mkt.shift(1)

    # 4. Volatility Dampener: Parkinson range volatility
    parkinson = (np.log(high/low)).pow(2).rolling(20).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 5. Signal Synthesis with Component Scaling
    # Normalize each component via SCALE to ensure additive stability
    combined = SCALE(vwap_pressure) + 0.5 * SCALE(gap_signal) + SCALE(lead_lag)
    raw_signal = combined * vol_dampener

    # 6. Faster decay to improve responsiveness to rapidly shifting regimes
    # Window set to 15 bars reduces signal lag as identified in insights
    decayed_signal = DECAYLINEAR(raw_signal, 15)

    # 7. Final cross-sectional normalization for stable beta-neutral projection
    return ZSCORE(RANK(decayed_signal))