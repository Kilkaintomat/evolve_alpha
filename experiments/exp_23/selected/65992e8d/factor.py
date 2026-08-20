from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, TS_MEAN, RANK, ZSCORE, SCALE, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and volume data
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # Calculate residual return to isolate idiosyncratic alpha
    # 252-day window provides stable structural risk estimate
    beta = REGBETA(ret, mkt, 252)
    residual_ret = ret - beta.shift(1) * mkt
    momentum_score = residual_ret.rolling(60).mean()

    # Calculate Parkinson volatility to estimate price range intensity
    # Using natural logs of High/Low to stabilize the proxy
    parkinson_vol = (np.log(h) - np.log(l))**2
    vol_smooth = EMA(parkinson_vol, 30)

    # Liquidity score using relative turnover ratio
    adv60 = TS_MEAN(val, 60)
    liq_score = SCALE(val / (adv60 + 1e-9))

    # Combine momentum and liquidity, modulated by inverse Parkinson volatility
    # This weights signals based on risk-adjusted trend persistence
    raw_signal = (RANK(momentum_score) * liq_score) / (vol_smooth + 1e-9)

    # Apply multi-stage smoothing to improve rank autocorrelation
    # DECAYLINEAR effectively reduces churn while maintaining signal strength
    final_factor = RANK(DECAYLINEAR(raw_signal, 20))

    return final_factor