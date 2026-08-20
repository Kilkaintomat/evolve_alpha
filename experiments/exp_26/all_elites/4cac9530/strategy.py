from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, REGBETA, TS_STD, LOG, ZSCORE, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for vector operations across secid
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure: Abnormal volume to capture liquidity-driven reversals
    # Using 60-bar baseline to identify relative volume shocks
    avg_vol = EMA(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 2. Momentum Components
    # Capture overnight gap and intraday session drift
    overnight = LOG(o / c.shift(1))
    intraday = LOG(c / o)
    
    # 3. Liquidity Signal: Amihud-like measure for price impact
    # 20-bar moving average to capture persistent liquidity states
    amihud = val / (ret.abs() + 1e-9)
    liquidity = ZSCORE(amihud.rolling(20).mean())

    # 4. Composite Signal Construction
    # Combine momentum, liquidity, and abnormal volume conditioning
    # 250-day EMA significantly reduces signal turnover
    raw_signal = (overnight + intraday) * (1.0 + liquidity) * abnormal_vol
    smoothed_signal = EMA(raw_signal, 250)

    # 5. Beta-Neutralization
    # Isolate idiosyncratic alpha from broad market exposure
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 6. Volatility Scaling
    # Dampen signal intensity during market turbulence
    vol_scaler = 1.0 / (TS_STD(mkt, 60) + 1e-9)
    final_signal = neutral_signal * vol_scaler

    # Return the RANK to enforce cross-sectional stationarity
    return RANK(final_signal)