from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, CORR, SIGNEDPOWER, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Price pressure: non-linear scaling to reduce outlier influence
    # SIGNEDPOWER(0.5) dampens extreme moves while preserving the sign of divergence
    raw_pressure = (c / vwap - 1)
    price_pressure = SIGNEDPOWER(raw_pressure, 0.5)

    # 2. Beta-sensitivity: lead-lag interaction with market returns
    # Captures shifts in beta-consistency not fully captured by projection
    # We use a 20-bar trailing correlation window
    beta_lead_lag = CORR(ret, mkt_ret.shift(1), 20)

    # 3. Liquidity weight: normalize volume to capture relative activity
    # Scaling by volatility ensures high-liquidity, low-noise names are prioritized
    vol_adj = RANK(vol) / (TS_STD(c, 20) + 1e-6)

    # 4. Construct composite signal: combine pressure and lead-lag interaction
    # The interaction captures alpha decay/drift relative to market regimes
    signal = (price_pressure * beta_lead_lag) * vol_adj

    # 5. Smoothing: 30-bar EMA to balance responsiveness and T+1 lag
    # Reduced window from 60 to 30 to combat high signal turnover regularizer costs
    smoothed = EMA(signal, 30)

    # Final cross-sectional ranking to standardize and prepare for book simulation
    return ZSCORE(smoothed)