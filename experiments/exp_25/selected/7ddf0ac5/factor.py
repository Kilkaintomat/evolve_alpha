from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE, TS_STD, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary data for signal calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    close_prev = SHIFT(close, 1)

    # 1. Microstructure Pressure: divergence from VWAP
    # Measures intraday exhaustion; normalized with ZSCORE for cross-sectional stability
    intraday_pressure = ZSCORE((close / vwap) - 1.0)

    # 2. Overnight Gap: captures regime shifts occurring outside trading hours
    # Provides distinct information from intraday microstructure pressure
    gap = ZSCORE(open_p / (close_prev + 1e-9) - 1.0)

    # 3. Volume Stability Filter: dampens signals during erratic liquidity events
    # Scaling by volume stability (inverse coefficient of variation) reduces noise
    vol_cv = TS_STD(volume, 20) / (TS_MEAN(volume, 20) + 1e-9)
    vol_stability = 1.0 / (vol_cv + 1e-9)

    # 4. Integrate components
    # Combined signal captures both overnight gaps and intraday pressure, scaled by liquidity reliability
    raw_signal = (intraday_pressure + gap) * vol_stability

    # 5. Persistence Enforcement
    # Decay window of 40 bars balances signal responsiveness and turnover cost efficiency
    smoothed_alpha = DECAYLINEAR(raw_signal, 40)

    # 6. Final cross-sectional normalization
    # RANK ensures ordinal stability and maintains the required long-only ranking structure
    return RANK(smoothed_alpha)