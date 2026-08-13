from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Flow Proxy: Capture institutional liquidity divergence
    # 20-bar window balances short-term responsiveness with signal stability
    flow_proxy = RANK(CORR(ret, vol, 20))

    # 2. Volatility-Adjusted VWAP Pressure: Price-Volume interaction
    # Parkinson range scaling filters out intraday noise
    log_range = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(20).median().pow(0.5) + 1e-9
    vwap_pressure = RANK(((close / vwap) - 1) / vol_adj)

    # 3. Overnight Gap component: Capturing overnight price discovery
    # Independent source of microstructure information
    gap = RANK(open_p / close.shift(1) - 1)

    # 4. Microstructure Drift: Short-term mean reversion, volatility-normalized
    # 5-bar window focuses on immediate price discovery
    micro_drift = RANK(ret.rolling(5).mean() / (ret.rolling(20).std() + 1e-9))

    # 5. Additive Composite with Non-Linear Amplification
    # SIGNEDPOWER amplifies conviction while maintaining directional order
    raw_signal = SIGNEDPOWER(flow_proxy + vwap_pressure + gap + 0.5 * micro_drift, 0.5)

    # 6. Temporal Smoothing: Reduced window to increase responsiveness
    # 15-bar decay manages churn while improving signal freshness
    smoothed = DECAYLINEAR(raw_signal, 15)

    # 7. Final cross-sectional ranking
    # Ensures uniform distribution for beta-neutral projection engine
    return RANK(smoothed)