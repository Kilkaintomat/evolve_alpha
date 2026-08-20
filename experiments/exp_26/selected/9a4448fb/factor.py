from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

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

    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday price reversion against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Information diffusion proxy
    # Scaled by volume intensity to focus on conviction-driven gaps
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 30) + 1e-9) # Use 30-day window for faster responsiveness
    gap_signal = gap * vol_rel

    # 3. Parkinson Volatility: Intraday range dampener
    # 60-day window to maintain stable structural volatility regime detection
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 4. Liquidity conditioning: Normalized turnover
    # Use shorter 30-day ADV window to stay current with regime shifts
    adv_window = TS_MEAN(vol, 30)
    liq_norm = turnover / (adv_window + 1e-6)

    # 5. Signal Synthesis
    # Use direct linear combination instead of tanh to keep cross-sectional tail spread intact
    raw_signal = (vwap_pressure + (0.5 * gap_signal)) * liq_norm * vol_dampener

    # 6. Apply decay: 45-day window to balance persistence with responsiveness
    decayed_signal = DECAYLINEAR(raw_signal, 45)

    # 7. Final Ranking: ZSCORE and RANK for cross-sectional stability
    return ZSCORE(RANK(decayed_signal))