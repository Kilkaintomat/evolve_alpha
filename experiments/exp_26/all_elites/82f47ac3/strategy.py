from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, SHIFT, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Overnight gap anomaly: captures sentiment drift distinct from intraday momentum
    # Using rank to keep signal in [-1, 1] range to avoid component dominance
    gap = RANK((open_p / SHIFT(close, 1)) - 1)

    # 2. Microstructure: Price divergence from VWAP (mean reversion)
    # Divergence from value-weighted fair price is a robust short-term signal
    # Parkinson vol accounts for noise; high range implies high noise
    log_range = (high / (low + 1e-9)).apply(np.log).pow(2)
    parkinson_vol = log_range.rolling(20).mean().pow(0.5)
    price_pressure = RANK(-(close - vwap) / (close * (parkinson_vol + 1e-6)))

    # 3. Market lead-lag: Capture beta-residual sensitivity using a longer window to reduce noise
    # Using linear regression beta to identify stocks lagging market moves
    market_lead_lag = RANK(REGBETA(ret, SHIFT(mkt_ret, 1), 60))

    # 4. Combine signals into a composite alpha
    # Addition is used to prevent the collapse of the alpha structure
    raw_factor = gap + price_pressure + market_lead_lag

    # 5. Smoothing to reduce churn and turnover costs
    # DECAYLINEAR(50) provides a robust weighted average that favors recent info while stabilizing the signal
    # This is critical to lower the annual turnover below 10x
    smoothed_factor = DECAYLINEAR(raw_factor, 50)

    # Final cross-sectional ranking to ensure the factor is relative and well-distributed
    return RANK(smoothed_factor)