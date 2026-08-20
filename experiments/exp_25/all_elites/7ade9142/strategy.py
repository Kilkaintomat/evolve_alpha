from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, SHIFT, EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into (begin, secid) matrices
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Overnight gap (Close-to-Open) to capture session-start sentiment
    # Using SHIFT(c, 1) as the reference close from previous bar
    gap = (o / SHIFT(c, 1)) - 1.0
    
    # 2. Parkinson Volatility: log(h/l)^2 normalized
    # Parkinson range is a more efficient volatility estimator than standard deviation
    parkinson = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson, 40) # Shortened window to 40 for responsiveness
    
    # 3. Amihud Liquidity Proxy: Return magnitude / turnover
    # Normalize by turnover to measure price impact per unit of volume
    amihud = abs(ret) / (turnover + 1e-9)
    liq_smooth = EMA(amihud, 40)
    
    # 4. Regime-Gate: Relative Strength (Price vs 200-day EMA)
    # Provides a faster-adapting market trend measure than a 252-bar rolling mean
    price_ema = EMA(c, 200)
    regime_gate = np.sign(c / price_ema - 1.0)
    
    # 5. Composite signal construction:
    # Combining reversal components (gap, volatility-adjusted liquidity) with trend regime
    # Use RANK for cross-sectional normalization to handle outliers
    micro_signal = RANK(liq_smooth) / (RANK(vol_smooth) + 1e-9)
    raw_signal = (ZSCORE(gap) + ZSCORE(micro_signal)) * regime_gate
    
    # 6. Final Ranking: Return standardized rank to maintain stability in long-only book
    # Final output is the stable cross-sectional rank of the combined signal
    return RANK(raw_signal)