from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, LOG, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations across secid
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Volume-Weighting logic: Identify relative volume to filter noisy gaps
    # Using 20-day mean volume as the base for comparison
    rel_vol = volume / TS_MEAN(volume, 20)
    
    # 2. Overnight Gap Factor: captures non-trading hours behavior.
    # Using a 5-day EMA to capture more transient liquidity shocks than the previous 20d.
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    gap_signal = EMA(overnight_gap, 5) * rel_vol
    
    # 3. Corwin-Schultz spread estimator (daily version):
    # Captures liquidity frictions without relying on price-volume noise.
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    illiquidity_proxy = spread.clip(0, 0.05) # Tightened clip to prioritize significant liquidity anomalies
    
    # 4. Multiplicative interaction: Gap signal scaled by liquidity friction
    # Weighting overnight gaps by the difficulty of trading them (spread).
    raw_signal = gap_signal * illiquidity_proxy
    
    # 5. Final ZSCORE and ranking to ensure cross-sectional stability.
    # Applying ZSCORE to the final combination to maintain regime-neutrality.
    return ZSCORE(raw_signal)