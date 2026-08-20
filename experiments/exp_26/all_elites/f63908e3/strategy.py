from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, TS_SUM, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure pressure: (close-vwap) divergence.
    # Captures intraday mean reversion potential.
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Amihud-inspired liquidity filter to suppress noise in illiquid names.
    # Using log of Amihud to keep values stable and resistant to outliers.
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liquidity_filter = np.log(amihud + 1e-9)

    # 3. Abnormal volume: identify liquidity shocks relative to 60d mean.
    # Normalized to reflect conviction in the price movement.
    avg_vol = TS_SUM(vol, 60) / 60
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 4. Volume-weighted medium-term trend (40d).
    # Captures informed momentum while filtering for volume conviction.
    vw_ret = EMA(ret * vol, 40) / (EMA(vol, 40) + 1e-9)

    # 5. Combined alpha mechanism: blend mean-reversion and momentum.
    # Applying quantile mapping (RANK) to clip outliers and stabilize rankings.
    # The factor combines pressure (reversion) and trend (momentum), weighted by liquidity/volume.
    raw_factor = RANK(-ZSCORE(pressure)) + RANK(ZSCORE(vw_ret * abnormal_vol)) - RANK(liquidity_filter)

    # 6. Final smoothing (EMA 60) to substantially reduce signal churn/turnover.
    # This forces higher rank autocorrelation to meet the targeted low-turnover regime.
    return EMA(raw_factor, 60)