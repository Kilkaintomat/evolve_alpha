from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure pressure: divergence from vwap
    pressure = (close / vwap) - 1.0
    
    # 2. Adaptive residualization using a shorter 60-bar window to adapt to market regimes
    # Uses REGBETA to strip out systematic risk dynamically
    beta = REGBETA(ret, mkt_ret, 60)
    resid_pressure = pressure - beta.shift(1) * mkt_ret

    # 3. Parkinson Range Volatility: Captures intraday microstructure stress
    # Log range squared provides a less noisy volatility proxy than turnover
    range_vol = ZSCORE(((high - low) / close).rolling(20).mean())

    # 4. Interact pressure with range volatility to isolate exhaustion signals
    # This interaction scales the pressure signal by regime-dependent volatility
    raw_signal = resid_pressure * range_vol

    # 5. Smooth with 35-bar DECAYLINEAR to improve information decay horizon
    # Shorter window reduces turnover-related costs identified in historical lineage
    smoothed_signal = DECAYLINEAR(raw_signal, 35)

    # 6. Rank for stable, long-only ranking
    return RANK(smoothed_signal)