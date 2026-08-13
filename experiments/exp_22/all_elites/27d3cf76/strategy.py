from __future__ import annotations
import pandas as pd
import numpy as np
from helper import QUANTILE, DECAYLINEAR, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Reversal Signal: 20-day price quantile to identify mean reversion potential
    # Extended window to 20 from 5 to reduce signal frequency and turnover
    reversal_raw = QUANTILE(c, 20, 0.2) / c

    # 2. Parkinson Volatility: Capture tail risk for risk-adjusted scaling
    # Parkinson range uses high/low spread to effectively capture risk regimes
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (EMA(parkinson, 40).replace(0.0, np.nan) ** 0.5 + 1e-9)

    # 3. Liquidity Conviction: Normalized volume dampens low-conviction signals
    # Helps differentiate reversal setups by trading volume relative to 60-day average
    log_vol = np.log1p(v)
    vol_dampener = EMA(log_vol, 60)
    rel_vol = log_vol / (vol_dampener.replace(0.0, np.nan))

    # 4. Composite signal combining reversal with risk and volume conviction
    # RANK ensures bounded signal distribution and cross-sectional stability
    combined_signal = RANK(reversal_raw) * vol_scaler * RANK(rel_vol)

    # 5. Smoothing with DECAYLINEAR to enforce persistence
    # This directly addresses the high turnover penalty observed in the parent
    return RANK(DECAYLINEAR(combined_signal, 30))