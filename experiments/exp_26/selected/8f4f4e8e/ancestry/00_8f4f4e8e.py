from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure (Intraday reversion)
    # Measures intraday price reversion against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Information diffusion proxy
    # Scaled by volume intensity to focus on conviction-driven gaps
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 30) + 1e-9) # Use 30-day window for faster responsiveness
    gap_signal = gap * vol_rel

    # 3. Adaptive Parkinson Volatility: Intraday range dampener
    # Use shorter window + EMA to make volatility regime detection more adaptive
    range_sq = (np.log(high) - np.log(low)).pow(2)
    parkinson = EMA(range_sq, 20)
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 4. Liquidity conditioning: Amihud-style impact proxy
    # Interaction between turnover and price range to identify forced liquidation scenarios
    liq_proxy = turnover / (TS_MEAN(vol, 30) + 1e-6)
    
    # 5. Signal Synthesis
    # Combine microstructure signals with non-linear liquidity interaction
    # Direct combination preserves tail spread better than tanh scaling
    raw_signal = (vwap_pressure + (0.6 * gap_signal)) * liq_proxy * vol_dampener

    # 6. Apply decay: 25-day window to balance persistence with responsiveness
    # Shortening from 45 to 25 to improve recency-weighted IC and Martin ratio
    decayed_signal = DECAYLINEAR(raw_signal, 25)

    # 7. Final Ranking: ZSCORE and RANK for cross-sectional stability
    # Enforces cross-sectional stationarity for the beta-neutral book
    return ZSCORE(RANK(decayed_signal))