from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Beta-neutral momentum: Calculate idiosyncratic return component
    # Neutralizing against mkt_ret improves residual performance as requested
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Long-horizon momentum signal to reduce turnover
    # 126-day lookback provides structural stability and reduces churn
    mom = resid_ret.rolling(126).mean()

    # 3. Microstructure proxy: Parkinson volatility
    # High range relative to mean indicates liquidity stress distinct from price vol
    parkinson_vol = (np.log(h / l) ** 2).rolling(20).mean() / (4.0 * np.log(2.0))

    # 4. Macro-conditioning: Brent oil trend
    # Capture energy-sector regime biases using a 126-day trend multiplier
    brent_trend = (brent - brent.shift(126)) / (brent.shift(126) + 1e-9)

    # 5. Composite signal synthesis
    # Neutralize signal with volatility to favor stable, high-conviction trends
    # Apply Brent trend multiplier to tune for macro-regime performance
    raw_signal = (mom / (TS_STD(resid_ret, 60) + 1e-6)) / (parkinson_vol + 1e-6)
    signal = raw_signal * brent_trend

    # Final cross-sectional ranking to standardize the signal output
    # Returning the final ranking allows the harness to pick the top 50 names
    return RANK(signal)