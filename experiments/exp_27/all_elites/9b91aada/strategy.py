from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Flow Proxy: Capture institutional volume-price divergence responsiveness
    # Using a 20-bar window to capture short-term regime liquidity shifts
    flow_proxy = RANK(CORR(ret, vol, 20))

    # 2. Volatility-Adjusted VWAP Pressure: Price-Volume interaction
    # Parkinson range volatility captures intraday noise to filter price divergence
    log_range = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(20).median().pow(0.5) + 1e-9
    vwap_pressure = RANK(((close / vwap) - 1) / vol_adj)

    # 3. Microstructure Signal: Intraday price discovery proxy
    # Replaces the rigid 252-day trend with a shorter-term mean-reversion component
    micro_drift = RANK(ret.rolling(5).mean())

    # 4. Additive Composite: Rank-based blending for outlier robustness
    # Blending components using ranks ensures consistent cross-sectional distribution
    raw_signal = flow_proxy + vwap_pressure + 0.5 * micro_drift

    # 5. Temporal Smoothing: Apply moderate decay to stabilize turnover
    # 30-bar decay balances signal churn with responsiveness to alpha decay
    smoothed = DECAYLINEAR(raw_signal, 30)

    # 6. Cross-sectional Ranking: Standardizes intensities for the beta-neutral book
    # Outputting RANK ensures the projection engine consumes uniform signal magnitudes
    return RANK(smoothed)