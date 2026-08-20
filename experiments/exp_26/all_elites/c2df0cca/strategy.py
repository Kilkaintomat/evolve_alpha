from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations across secid
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Refined Overnight Gap Factor: captures non-trading hours behavior.
    # Using a 40-day EMA to smooth transient overnight noise into structural signal.
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    rel_vol = vol / vol.rolling(60).mean()
    gap_signal = EMA(overnight_gap * rel_vol, 40)
    
    # 2. Daily Parkinson Range Volatility: captures intraday range as a proxy for microstructure risk.
    # This term differentiates the mechanism from plain momentum models.
    log_range = LOG(high / low)
    parkinson_vol = (log_range ** 2).rolling(20).mean().pow(0.5)
    
    # 3. Corwin-Schultz spread estimator (daily version):
    # Captures liquidity frictions more robustly using high-low relationships.
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    
    # 4. Additive Composite Construction:
    # Using ZSCORE for each component to ensure balanced contribution and stability.
    # We subtract parkinson_vol to penalize high intraday volatility (risk-adjustment).
    raw_signal = ZSCORE(gap_signal) - ZSCORE(parkinson_vol.clip(0, 0.5)) + ZSCORE(spread.clip(0.01, 0.5))
    
    # 5. Final RANK normalization to enforce strict cross-sectional distribution and low-churn.
    return RANK(raw_signal)