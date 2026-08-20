from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, TS_SUM, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure pressure: (close-vwap) divergence, scaled by Parkinson Volatility
    # Parkinson range proxies intraday noise; scaling prevents pressure signals being dominated by high-vol regimes.
    log_range_sq = (np.log(h / (l + 1e-9)))**2
    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))
    rel_pressure = (c - vwap) / (c * (np.sqrt(parkinson_vol) + 1e-9))

    # 2. Abnormal volume: identify liquidity shocks relative to 60d mean
    # This helps weight the importance of the price-pressure signal
    avg_vol = TS_SUM(vol, 60) / 60
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 3. Volume-weighted return trend: 10d window for information diffusion
    # Normalizing with volume to capture informed trading direction
    vw_ret = EMA(ret * vol, 10) / (EMA(vol, 10) + 1e-9)

    # 4. Cross-sectional ranking to minimize influence of extreme outliers
    # Rank is more robust than ZSCORE in regimes with frequent price gaps
    rank_pressure = RANK(-rel_pressure)
    rank_vw_ret = RANK(vw_ret * abnormal_vol)

    # 5. Combined alpha mechanism
    raw_factor = rank_pressure + rank_vw_ret

    # 6. Apply final smoothing via DECAYLINEAR to increase persistence
    # A 25-bar window balances turnover costs against the loss of alpha information
    return DECAYLINEAR(raw_factor, 25)