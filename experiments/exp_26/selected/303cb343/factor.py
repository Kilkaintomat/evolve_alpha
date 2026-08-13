from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close_lag = close.shift(1)

    # 1. Overnight Gap Factor: captures non-trading hours behavior.
    # EMA(40) smoothing window used to reduce responsiveness to single-day noise and lower churn.
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    rel_vol = vol / (vol.rolling(60).mean() + 1e-9)
    gap_signal = EMA(overnight_gap * rel_vol, 40)

    # 2. Corwin-Schultz spread estimator (daily version):
    # Captures liquidity frictions more robustly using high-low relationships.
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)) + 1e-9)
    # Removed restrictive clipping to allow tail liquidity regimes to dominate the signal.
    illiquidity_proxy = spread.clip(0, 1.0)

    # 3. Additive combination of signals:
    # Using rank-based addition to ensure signals contribute to the cross-section without multiplicative volatility.
    raw_signal = RANK(gap_signal) + RANK(illiquidity_proxy)

    # 4. Final ZSCORE for cross-sectional stability across market regimes.
    return ZSCORE(raw_signal)