from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required inputs and unstack to wide format
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Overnight Gap Reversal: Gap often reverts in early morning trading
    overnight = (open_p / SHIFT(close, 1)) - 1
    
    # 2. Intraday Divergence: VWAP vs Close weighted by relative volume
    # This captures liquidity pressure as trade intensity deviates from mean price
    vwap = val / vol.replace(0, float('nan'))
    divergence = (vwap - close) / close
    vol_norm = vol / vol.rolling(60).mean()
    pressure = divergence * vol_norm

    # 3. Combine components and residualize against market moves to focus on idiosyncratic alpha
    # Signal is a mixture of gap reversal and microstructure pressure
    raw_signal = -(overnight + pressure)
    beta = REGBETA(raw_signal, mkt, 250)
    resid = raw_signal - (SHIFT(beta, 1) * mkt)

    # 4. Smoothing: 40 bars provides a balance between decay and turnover control
    # This window avoids the stagnation of 60-bar filters while curbing extreme churn
    smoothed = DECAYLINEAR(resid, 40)

    # 5. Cross-sectional normalization for stable long-only book ranking
    return ZSCORE(smoothed)