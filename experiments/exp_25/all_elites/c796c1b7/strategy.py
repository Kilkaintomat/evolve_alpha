from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Using Parkinson range as a volatility normalizer for the pressure signal
    price_range = (h - l) + 1e-9
    price_pressure = (c - vwap) / price_range

    # 2. Liquidity feedback: Volume-weighted anomaly to capture institutional flow
    # Captures liquidity imbalance when price is off-VWAP during high turnover events
    vol_anomaly = (vwap / (c + 1e-9)) * turnover

    # 3. Lead-lag interaction with market returns
    # Captured using 5-day lagged market return to handle beta-residual predictive power
    lagged_mkt = mkt_ret.shift(5).rolling(10).mean()
    pressure_interaction = price_pressure * lagged_mkt * vol_anomaly

    # 4. Dual-decay mechanism to manage turnover
    # Increased decay windows (20/120) to smooth signal and reduce churn below the 0.9 autocorr threshold
    fast_signal = DECAYLINEAR(pressure_interaction, 20)
    slow_signal = DECAYLINEAR(pressure_interaction, 120)
    smoothed_alpha = 0.4 * fast_signal + 0.6 * slow_signal

    # 5. Final cross-sectional ranking
    # RANK ensures robust signal weighting in the long-only book, ignoring index scale
    return RANK(smoothed_alpha)