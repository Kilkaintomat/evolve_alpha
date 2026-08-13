from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Microstructure: Intraday price pressure (Close vs VWAP)
    # Captures mean-reversion tendencies relative to the day's average trade price
    price_pressure = (close / vwap) - 1.0

    # 2. Volatility Damping: Parkinson range with extended lookback
    # Using a 60-day window to reduce denominator noise
    prange = (high / (low + 1e-6))
    vol_scale = TS_MEAN(prange, 60)
    
    # 3. New: Realized volatility dampener (252-day)
    # Dampens signal in high-volatility regimes to protect from drawdown
    realized_vol = TS_STD(ret, 252)
    damped_pressure = price_pressure / (vol_scale + 1e-6) / (1.0 + realized_vol * 10)

    # 4. Liquidity weighting: Volume ratio (log-normalized to prevent outliers)
    # Signals where price movement is backed by abnormal volume
    vol_ratio = volume / TS_MEAN(volume, 20)
    raw_alpha = damped_pressure * np.log1p(vol_ratio)

    # 5. Smoothing: Increased decay window (80) to reduce turnover penalty
    # Balances responsiveness with lower-frequency structural persistence
    alpha = DECAYLINEAR(raw_alpha, 80)

    # 6. Beta-neutralization
    # Isolate idiosyncratic return by removing market sensitivity
    beta = REGBETA(ret, mkt, 60)
    factor = alpha - (beta.shift(1) * mkt)

    # 7. Cross-sectional ranking
    # Final ranking for long-only book stability
    return RANK(factor)