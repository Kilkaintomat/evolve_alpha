from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Microstructure pressure: Close relative to VWAP
    # Measures intraday price divergence as a proxy for liquidity-driven mispricing
    vwap_pressure = (close / vwap) - 1

    # 2. Parkinson Volatility: robust measure of daily range dispersion
    # Used to normalize the pressure signal, penalizing names with extreme, noisy ranges
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(log_range, 20).pow(0.5)

    # 3. Abnormal Volume: focus on institutional-scale liquidity
    # Normalized volume to isolate high-conviction participation from retail noise
    vol_mean = TS_MEAN(volume, 60)
    abnormal_vol = volume / (vol_mean + 1e-9)

    # 4. Construct composite microstructure signal
    # Pressure interacted with abnormal volume, normalized by Parkinson vol to suppress lottery-risk outliers
    raw_signal = (vwap_pressure * abnormal_vol) / (vol_adj + 1e-6)

    # 5. Multi-scale decay (126-bar)
    # Aligning signal with longer horizons to reduce turnover and meet the turnover_reg target
    # This ensures signal durability against the T+1 execution lag and costs
    smoothed = DECAYLINEAR(raw_signal, 126)

    # FINAL: ZSCORE(RANK) for cross-sectional stability
    # Provides a clean distribution for the beta-neutral book projection (B2)
    return ZSCORE(RANK(smoothed))