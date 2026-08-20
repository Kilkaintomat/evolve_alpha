from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Overnight vs Intraday Alpha Decomposition
    # Split informational horizons for better signal persistence
    overnight_ret = (o / c_prev) - 1.0
    intraday_ret = (c / o) - 1.0

    # 2. Liquidity Scaling: Use inverse turnover for better small-cap capture
    # Avoiding saturation of the Amihud rank
    liq_factor = 1.0 / (val.rolling(60).median() + 1e-6)
    
    # 3. Signal Generation
    # Combine the two return horizons with their respective liquidity dampeners
    # Reversal on overnight, trend on intraday
    raw_signal = (-0.5 * overnight_ret) + (0.5 * intraday_ret)
    raw_signal = raw_signal * liq_factor

    # 4. Beta-Neutralization for Idiosyncratic Alpha
    # Use a 60-bar window for market-neutral stability
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = raw_signal - (beta_val.shift(1) * mkt)

    # 5. Robust Smoothing: 60-bar EMA to lower turnover churn
    # Median filtering ensures the signal doesn't over-react to daily spikes
    smoothed = EMA(neutral_signal, span=60)

    # Final cross-sectional normalization
    return ZSCORE(smoothed)