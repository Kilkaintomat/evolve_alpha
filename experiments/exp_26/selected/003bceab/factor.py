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
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday price reversion against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Information diffusion proxy
    # Scaled by volume intensity to focus on conviction-driven gaps
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 3. Parkinson Volatility: Intraday range dampener
    # 60 day window captures structural volatility without excessive noise
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 4. Liquidity conditioning: Normalized turnover
    # Uses 60-day ADV to respond to current market liquidity state
    adv_window = TS_MEAN(vol, 60)
    liq_norm = turnover / (adv_window + 1e-6)

    # 5. Macro-trend Filter: USDRUB regime modulation
    # Dampens signals during high FX volatility periods to reduce tail risk
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(usd_trend.abs().rolling(60).std())

    # 6. Signal Synthesis: Combined microstructure, gap, and macro-conditioning
    # Using ZSCORE instead of tanh to preserve tail-end signal granularity
    raw_signal = (vwap_pressure + (0.5 * gap_signal)) * liq_norm * vol_dampener * macro_gate

    # 7. Apply decay: 60-day window to maximize responsiveness while maintaining persistence
    decayed_signal = DECAYLINEAR(raw_signal, 60)

    # 8. Final Ranking: Cross-sectional ZSCORE to stabilize output distribution
    return ZSCORE(decayed_signal)