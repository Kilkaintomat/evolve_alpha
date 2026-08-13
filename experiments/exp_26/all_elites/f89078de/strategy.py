from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, RANK, REGBETA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Decomposition: Capture overnight vs intraday components
    # Separating horizons allows for better exploitation of microstructure patterns
    overnight_ret = (o / c_prev) - 1.0
    intraday_ret = (c / o) - 1.0

    # 2. Lead-lag Alpha: Capture cross-sectional beta asymmetry
    # Identify lead-lag effect using correlation with prior market movement
    lead_lag = CORR(ret, mkt.shift(1), 20)

    # 3. Liquidity Scaling: Normalize turnover impact
    # Prevents illiquid names from over-weighting in the B2 book, lowering alpha noise
    liq_factor = 1.0 / (val.rolling(60).median() + 1e-6)

    # 4. Signal Synthesis: Combining reversal/momentum with lead-lag conviction
    # Use lead-lag to weight the momentum drift for higher alpha conviction
    raw_signal = ((-0.5 * overnight_ret) + (0.5 * intraday_ret)) * (1.0 + lead_lag)
    raw_signal = raw_signal * liq_factor

    # 5. Beta-Neutralization
    # Standard neutralisation on 60-day window to maintain market-agnostic rank
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = raw_signal - (beta_val.shift(1) * mkt)

    # 6. Improved Smoothing: DECAYLINEAR provides better recency response than EMA
    # This reduces signal lag while maintaining turnover control
    smoothed = DECAYLINEAR(neutral_signal, 60)

    # Return ZSCORE for cross-sectional alignment in B2 projection
    return ZSCORE(smoothed)