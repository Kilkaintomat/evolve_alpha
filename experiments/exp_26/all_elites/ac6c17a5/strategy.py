from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume extraction for cross-sectional analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c_lag = c.shift(1)
    
    # 1. Microstructure: Parkinson Range Volatility for adaptive normalization
    # True range captures intraday dispersion better than close-to-close returns
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(20).mean().pow(0.5)
    
    # 2. Overnight Gap Factor: idiosyncratic sentiment
    # Normalized by relative volume to capture institutional conviction gap
    rel_vol = vol / vol.rolling(60).mean()
    overnight_gap = LOG(o / c_lag.replace(0, np.nan)) * rel_vol
    
    # 3. Liquidity: Corwin-Schultz spread estimator
    # Robust measure of transaction cost friction used to identify liquidity premiums
    ratio = (LOG(h / l))**2
    beta = ratio.rolling(2).max().rolling(60).mean()
    gamma = (LOG(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    
    # 4. Synthesize signals with volatility scaling
    # Parkinson range normalizes components to prevent signal saturation during high-vol regimes
    raw_signal = (ZSCORE(overnight_gap) + ZSCORE(spread)) / (parkinson_vol + 1e-9)
    
    # 5. Hybrid smoothing: EMA(60) for stable trend + 5-bar Delta for short-term friction
    # This combination balances regime-aware momentum with fast microstructure reaction
    smoothed_trend = EMA(raw_signal, 60)
    fast_friction = DELTA(raw_signal, 5)
    
    return ZSCORE(smoothed_trend + 0.5 * fast_friction)