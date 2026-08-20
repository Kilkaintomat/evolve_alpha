from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RSQUARE_T, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Beta-Residualization: Calculate idiosyncratic return components
    # Using a 60-day rolling window to dynamically adjust for beta regime shifts
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Trend Quality: R-squared of price path persistence
    # Use 15-day for fast responsiveness and 60-day for structural persistence
    trend_fast = RSQUARE_T(c, 15)
    trend_slow = RSQUARE_T(c, 60)
    trend_quality = (trend_fast + 0.5 * trend_slow)

    # 3. Volatility Normalization: Use Parkinson range for robust dispersion measurement
    # Parkinson range is better at capturing intraday volatility than return Std
    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2).rolling(20).mean()
    vol_norm = 1.0 / (parkinson + 1e-4)

    # 4. Liquidity Constraint: Rank-normalized turnover proxy
    # Ranking the Amihud proxy prevents extreme illiquid spikes from dominating
    amihud = (resid_ret.abs()) / (val + 1e-8)
    liq_adj = 1.0 - RANK(amihud.rolling(20).mean())

    # 5. Composite Signal: Aggregate quality, risk-norm, and liquidity factors
    # Combining these ensures the signal captures idiosyncratic persistence in low-vol, high-liquidity regimes
    raw_signal = trend_quality * vol_norm * liq_adj

    # 6. Final Ranking: Neutralizes absolute scale, focuses on relative performance across the 50-name pool
    return RANK(raw_signal)