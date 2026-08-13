from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Path Quality: Parkinson range volatility as a robust dispersion proxy
    # Measures intraday range intensity; higher values indicate potential liquidity stress
    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
    vol_norm = TS_STD(parkinson, 20)

    # 2. Relative Volume: Capture abnormal liquidity flows that often precede reversals
    # Normalized by 20-day mean to isolate volume surges
    rel_vol = volume / TS_MEAN(volume, 20)

    # 3. Microstructure Signal: Combine liquidity stress with flow dynamics
    # We look for high-volatility, abnormal-volume scenarios, indicative of microstructure mismatch
    # The signal is smoothed over 20 days to improve stability while keeping turnover within limits
    raw_signal = (vol_norm * rel_vol)
    smoothed = EMA(raw_signal, 20)

    # 4. Sign-flip and Rank: Apply reverse rank to capture mean-reversion propensity
    # ZSCORE normalization ensures the cross-section is stable for the projection harness
    return -1 * RANK(smoothed)