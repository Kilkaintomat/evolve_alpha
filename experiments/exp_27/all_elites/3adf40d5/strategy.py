from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for vectorization
    c = panel['close'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz Spread approximation (high/low spread)
    # Captures liquidity-based anomalies by estimating intraday volatility dispersion
    hl_ratio = (np.log(hi / lo) ** 2) / (4 * np.log(2))
    spread = hl_ratio.rolling(20).mean().pow(0.5)
    
    # 2. VWAP pressure: Normalized institutional imbalance
    # Scaled by liquidity rank to ensure signal viability in the top-50 universe
    pressure = (c / vw - 1) * RANK(vol)
    
    # 3. Volatility-normalized trend: Parkinson range based trend
    # Parkinson range provides a more stable volatility measure than return-based stdev
    trend = (c / c.shift(20) - 1) / (spread + 1e-6)
    
    # 4. Macro conditioning: Interaction with FX volatility
    # Captures regime-dependent performance sensitivities to ruble shocks
    fx_corr = CORR(c.pct_change(), fx.pct_change(), 40)
    
    # 5. Hybrid Alpha combining microstructure pressure and trend
    # Using a 0.6/0.4 weight bias toward pressure as it captures faster micro-anomalies
    raw_signal = (pressure * 0.6) + (trend * 0.4)
    conditioned = raw_signal * (1 + ZSCORE(fx_corr))
    
    # 6. Smoothing: 20-day EMA to balance responsiveness with turnover penalty
    # Replaces slower 40-bar DECAYLINEAR to increase signal decay horizon
    smoothed = EMA(conditioned, 20)
    
    # 7. Final cross-sectional ranking ensures robustness for beta-neutral book
    return RANK(smoothed)