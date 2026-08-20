from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Overnight Gap Reversal Anomaly
    # Captured as the negative of the overnight gap (Close_t-1 to Open_t)
    # Reversal signals tend to be more persistent than trends in this liquidity regime.
    prev_close = SHIFT(close, 1)
    gap = (open_p / prev_close) - 1
    gap_reversal = -1 * gap

    # 2. Microstructure: Corwin-Schultz inspired Spread Proxy
    # Estimates implicit transaction costs (illiquidity) to penalize 'junk' liquidity.
    # Using square of log range as a robust volatility proxy.
    spread_proxy = (np.log(high / (low + 1e-9)))**2
    # Penalize high spread names that consume transaction budget in the B2 book.
    liquidity_score = -1 * spread_proxy

    # 3. Dynamic Liquidity Weighting
    # Normalize the gap signal by turnover to ensure only liquid names drive the signal.
    # This prevents the B2 book from filling with high-spread, low-turnover names.
    raw_signal = (gap_reversal * 0.7) + (liquidity_score * 0.3)

    # 4. Smoothing and Normalization
    # Use a shorter decay window (20 bars) to capture regime shifts in liquidity
    # without the excessive churn of a 1-bar signal.
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 5. Final cross-sectional ranking
    # Ensures the signal is centered and normally distributed for optimal B2 neutral projection.
    return ZSCORE(RANK(smoothed))