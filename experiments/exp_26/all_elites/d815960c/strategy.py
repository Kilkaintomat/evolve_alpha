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

    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
    # Captures intraday mean-reversion potential against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Capture discontinuous information diffusion
    # Scaled by volume to filter low-conviction overnight price noise
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 3. Parkinson Volatility: Intraday range volatility proxy
    # Used to gate the signal away from high-noise, high-volatility regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 4. Liquidity conditioning: normalize by rolling average turnover
    # Using a 120-day window to distinguish structural liquidity from noise
    adv_window = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv_window + 1e-6)

    # 5. Signal Synthesis: Combine pressure, gap, and dampener
    # Addition allows individual alpha components to contribute independently
    raw_signal = (vwap_pressure + (0.5 * gap_signal)) * liq_norm * vol_dampener

    # 6. Apply decay: Increased to 120 to improve persistence and reduce turnover cost
    decayed_signal = DECAYLINEAR(raw_signal, 120)

    # 7. Final Ranking: ZSCORE and RANK to ensure cross-sectional neutrality for B2 projection
    return ZSCORE(RANK(decayed_signal))