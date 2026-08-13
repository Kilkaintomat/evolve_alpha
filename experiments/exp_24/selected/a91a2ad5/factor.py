from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Raw data extraction for intraday microstructure calculations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Capture intraday mean-reversion signal
    # Using relative position in high-low range (0 to 1)
    range_val = h - lo
    range_val = range_val.replace(0, np.nan).fillna(method='ffill')
    rel_pos = (c - lo) / range_val

    # 2. Parkinson volatility for risk-normalization
    # Captures intraday range volatility which is more robust than close-to-close std
    parkinson_vol = (np.log(h) - np.log(lo))**2
    vol_smooth = EMA(parkinson_vol, 20)

    # 3. Create microstructure signal pressure
    # Subtracting the mean relative position captures deviation from the intraday norm
    signal = (rel_pos - 0.5) / (vol_smooth + 1e-6)

    # 4. Integrate liquidity conditioning
    # Higher turnover indicates more liquid assets, which tend to have more stable microstructure
    liq_factor = EMA(turnover, 60)
    refined_signal = signal * liq_factor

    # 5. Temporal smoothing to reduce turnover
    # Using a 60-day DECAYLINEAR to ensure long-term stability and reduce transaction costs
    final_signal = DECAYLINEAR(refined_signal, 60)

    # Return cross-sectional rank
    return RANK(final_signal)