from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data for microstructure analysis
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Parkinson range volatility: log(h/l)^2 normalized over 60 days
    # More stable proxy for intraday vol compared to close-to-close returns
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)

    # 2. Amihud liquidity friction proxy: abs(ret) / turnover
    # Smoothed over 60 days to reduce noise impact on ranking
    amihud_proxy = EMA(abs(ret) / (v + 1e-9), 60)

    # 3. Abnormal volume with DECAYLINEAR smoothing
    # DECAYLINEAR reduces high-frequency spikes in volume data compared to simple mean
    avg_vol = DECAYLINEAR(v, 60)
    abn_vol = v / (avg_vol + 1e-9)

    # 4. Component-wise normalization to stabilize cross-sectional interaction
    # Applying ZSCORE to components before division prevents outliers from dominating the raw_signal
    z_amihud = ZSCORE(amihud_proxy)
    z_vol = ZSCORE(vol_smooth)
    z_abn = ZSCORE(abn_vol)

    # 5. Composite liquidity-risk signal
    # Risk increases when liquidity frictions are high relative to volatility, modulated by abnormal volume activity
    raw_signal = (z_amihud / (z_vol + 1e-9)) * z_abn

    # 6. Cross-sectional RANK to provide stable positioning for the 10-stock long-only book
    # Enforcing uniform rank reduces the impact of extreme outliers across the 50-name pool
    return RANK(raw_signal)