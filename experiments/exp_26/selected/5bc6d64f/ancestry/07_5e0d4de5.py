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
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 3. Parkinson Volatility: Intraday range dampener
    # Increased window to 60 days to improve alignment with structural liquidity metrics
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 4. Liquidity conditioning: Normalized turnover
    # Uses 120-day ADV to distinguish structural liquidity from transitory noise
    adv_window = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv_window + 1e-6)

    # 5. Signal Synthesis: Combined microstructure and gap logic
    # Apply tanh to force non-linear response and mitigate extreme outlier volatility
    raw_signal = np.tanh((vwap_pressure + (0.5 * gap_signal)) * liq_norm * vol_dampener)

    # 6. Apply decay: 150-day window to maximize persistence and lower turnover
    # Higher decay reduces churn costs at the trade-off of responsiveness
    decayed_signal = DECAYLINEAR(raw_signal, 150)

    # 7. Final Ranking: ZSCORE and RANK for cross-sectional stability
    return ZSCORE(RANK(decayed_signal))