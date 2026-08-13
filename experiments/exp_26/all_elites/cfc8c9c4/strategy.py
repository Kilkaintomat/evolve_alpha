from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Responsive Intraday Volume Drift: Capturing liquidity-driven price discovery
    # Replacing stagnant seasonality with volume-weighted intraday drift
    intra_drift = (close / (vwap + 1e-9)) - 1.0
    vol_shock = vol / TS_MEAN(vol, 60)
    drift_signal = intra_drift * vol_shock

    # 2. Intraday Pressure: Decomposed overnight gap and microstructure reversion
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_pressure = overnight_gap - intra_drift

    # 3. Volatility Term Structure: Detecting regime-specific instability
    # Comparing short-term (10d) vs medium-term (60d) volatility
    parkinson_10d = (np.log(high) - np.log(low)).pow(2).rolling(10).mean().pow(0.5)
    parkinson_60d = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_term_structure = parkinson_10d / (parkinson_60d + 1e-9)

    # 4. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    log_hl = np.log((high / low).clip(1e-9, None))
    spread = EMA((log_hl - np.log(TS_MAX(high, 2) / TS_MIN(low, 2))) / 3.0, 60)
    liquidity_gate = 1.0 / (1.0 + RANK(spread.clip(0, None)))

    # 5. Signal Synthesis: Combined components with adaptive gates
    # Balancing microstructure drift, overnight sentiment, and vol-term structure
    raw_signal = (0.4 * ZSCORE(drift_signal) + 
                  0.4 * ZSCORE(intraday_pressure)) * liquidity_gate / (1.0 + RANK(vol_term_structure))

    # 6. Smoothing: 12-day EMA to balance responsiveness and signal turnover
    # Adjusted from 20d to improve recency-weighted statistics without excessive churn
    return RANK(EMA(raw_signal, 12))