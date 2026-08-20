from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Capture overnight information leakage via gap recovery
    # Gap is the divergence between market close and subsequent open
    prev_close = c.shift(1)
    gap = (o - prev_close) / prev_close

    # 2. Identify abnormal volume spikes indicating institutional interest
    # Using volume relative to its 60-day moving average
    vol_ma = v.rolling(60).mean()
    abnormal_vol = v / (vol_ma + 1e-9)

    # 3. Beta-residualization to isolate idiosyncratic alpha
    # Subtract market factor to ensure the alpha is not just directional beta exposure
    beta = REGBETA(ret, mkt, 250)
    residual_ret = ret - beta.shift(1) * mkt

    # 4. Combine signals into a composite alpha factor
    # Lean into stocks that reverse overnight gaps with high conviction (volume)
    raw_signal = (-gap) * RANK(abnormal_vol) * residual_ret.rolling(5).mean()

    # 5. Volatility dampening using Parkinson range (High-Low)
    # Provides a faster, more robust volatility estimate than standard deviation
    parkinson = (np.log(h) - np.log(l))**2
    vol_scale = parkinson.rolling(5).mean().pow(0.5)
    scaled_signal = raw_signal / (vol_scale + 1e-9)

    # 6. Apply decay to manage turnover and improve persistence
    # A 15-day window balances responsiveness with structural stability
    return DECAYLINEAR(scaled_signal, 15)