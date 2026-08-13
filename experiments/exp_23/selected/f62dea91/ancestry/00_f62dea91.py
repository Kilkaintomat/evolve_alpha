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
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (high/low ratio)
    # Captures liquidity premium/discount in prices
    gamma = np.log(high / low) ** 2
    cs_spread = gamma.rolling(2).mean()

    # 2. Intraday price pressure (Close vs VWAP)
    price_pressure = (close / vwap) - 1.0

    # 3. Volatility Damping: Realized volatility (252-day)
    # Suppress signal in trend-breaking, high-volatility regimes
    realized_vol = TS_STD(ret, 252)
    damped_alpha = (price_pressure - cs_spread) / (1.0 + realized_vol * 5.0)

    # 4. Smoothing: Extended decay window to reduce turnover
    # 180 bars forces structural persistence over transient noise
    smoothed_alpha = DECAYLINEAR(damped_alpha, 180)

    # 5. Beta-neutralization
    # Isolate idiosyncratic return by removing market sensitivity
    beta = REGBETA(ret, mkt, 60)
    factor = smoothed_alpha - (beta.shift(1) * mkt)

    # 6. Quality Filter: Scale by turnover rank
    # Ensures the signal is best expressed in liquid, institutionally-traded names
    final_factor = factor * RANK(turnover)

    # 7. Final Z-score ranking for cross-sectional stability
    return RANK(final_factor)