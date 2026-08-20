from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, RANK, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    adj = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized close-to-VWAP pressure to capture execution pressure
    # Captured as ZSCORE to remain stationary in cross-section
    pressure = ZSCORE((close - panel['vwap'].unstack('secid')) / (close + 1e-9))

    # 2. Institutional Flow Proxy: Price-Volume Correlation
    # Rank ensures robustness against extreme volatility in volume
    price_ret = adj / adj.shift(1) - 1.0
    pv_corr = RANK(TS_CORR(price_ret, vol, 40))

    # 3. Liquidity Risk: Amihud Illiquidity Ratio (30-day median)
    # Rank-based normalization captures the relative cost of liquidity
    amihud = RANK((ret.abs() / (val + 1e-9)).rolling(30).median())

    # 4. Macro Regime Gating: Continuous tanh-scaled USDRUB trend filter
    # Soft modulation allows the signal to scale intensity based on macro environment
    fx_trend = (usdrub / usdrub.shift(40) - 1.0)
    regime_mod = np.tanh(15.0 * fx_trend)

    # 5. Composite signal synthesis
    # Combining microstructure, liquidity, and momentum, modulated by macro-trend
    # Sum of ranks prevents dominance by high-volatility outlier assets
    raw_signal = (-pressure + pv_corr - amihud) * regime_mod

    # 6. Final smoothing and normalization
    # 20-day EMA provides a balance between persistence and responsiveness to decay
    # Final ZSCORE ensures cross-sectional consistency for beta-neutral projection
    smoothed = EMA(raw_signal, span=20)
    return ZSCORE(smoothed)