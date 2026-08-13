from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for price, volume, and intraday range
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Parkinson Range Volatility: Captures intraday risk-premia diffusion
    # Used as a proxy for volatility regime to scale the signal dynamically
    parkinson_vol = (np.log(h / (l + 1e-9)))**2 / (4 * np.log(2))
    vol_regime = EMA(parkinson_vol, 60)
    
    # 2. Liquidity-adjusted Reversal: Residualized by trailing abnormal volume
    # Abnormal volume filters out noise and identifies high-liquidity impact events
    avg_vol = EMA(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    rev_signal = -1.0 * (ret - TS_MEAN(ret, 20)) / (abnormal_vol + 1e-9)

    # 3. Volatility-conditioned Alpha construction
    # Scale alpha by inverse volatility-regime to prioritize low-volatility/stable regimes
    # Higher parkinson vol indicates high uncertainty, dampening the signal
    raw_alpha = ZSCORE(rev_signal) * (1.0 / (vol_regime + 1e-9))

    # 4. Smoothing: EMA-90 to ensure signal persistence beyond execution decay horizon
    # Reduced turnover by balancing reactivity with longer lookback periods
    smoothed_alpha = EMA(raw_alpha, 90)

    # 5. Final RANK cross-sectional output
    # Ensures robustness to volatility outliers and regime shifts
    return RANK(smoothed_alpha)