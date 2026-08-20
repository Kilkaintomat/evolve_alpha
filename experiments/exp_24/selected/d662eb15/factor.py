from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    # Using adj_close for returns and volume/shares for liquidity
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Idiosyncratic return extraction (Beta-neutrality)
    # 252-day beta captures long-term structural sensitivity for hedging
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity-adjusted Momentum
    # Using relative volume/turnover to better normalize price impact across scales
    # Adding 1e-9 to prevent division by zero in liquidity-starved regimes
    liquidity_score = idiosyncratic_ret / (v + 1e-9)

    # 3. Volatility Regime Dampener
    # Parkinson range (High/Low) to normalize signal by local microstructure volatility
    p_vol = (np.log((h / lo).replace([np.inf, -np.inf], 1.0))**2).rolling(10, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 4. Structural Trend Signal
    # DecayLinear (120 bars) prioritizes recent information while maintaining persistence
    smoothed_trend = DECAYLINEAR(liquidity_score / (vol_dampener + 0.5), 120)

    # 5. Final Ranking
    # Cross-sectional rank ensures consistent participation for the long-only book
    return RANK(smoothed_trend)