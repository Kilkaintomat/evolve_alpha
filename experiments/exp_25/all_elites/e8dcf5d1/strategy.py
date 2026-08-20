from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for price-volume microstructure analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure pressure metric: normalized divergence from VWAP
    # This captures short-term liquidity-driven price displacement
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Abnormal volume intensity: current volume relative to 60-day average
    # Divergences are more reliable predictors when accompanied by volume expansion
    avg_vol = TS_MEAN(v, 60)
    volume_intensity = v / (avg_vol + 1e-9)

    # 3. Lead-lag market interaction: adapt signal to 5-day market regimes
    # This interaction filters pressure signal based on market-wide liquidity shocks
    lagged_mkt = mkt_ret.shift(1).rolling(5).mean()
    raw_signal = price_pressure * volume_intensity * lagged_mkt

    # 4. Dual-horizon decay mechanism
    # Fast (5-bar) component captures short-term microstructure reversal
    # Slow (60-bar) component ensures trend persistence and dampens turnover
    fast_comp = DECAYLINEAR(raw_signal, 5)
    slow_comp = DECAYLINEAR(raw_signal, 60)
    blended_signal = 0.3 * fast_comp + 0.7 * slow_comp

    # 5. Final cross-sectional ranking
    # Ensures the signal is robust and neutral across the universe
    return RANK(blended_signal)