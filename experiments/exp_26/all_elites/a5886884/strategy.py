from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, DECAYLINEAR, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Idiosyncratic alpha: Beta-neutral residual return
    # Isolates stock-specific performance to satisfy beta-residual target
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity Measure: Amihud illiquidity
    # Used to capture microstructure frictions and signal quality
    amihud = (residual_ret.abs() / (value + 1e-9)).rolling(60).median()
    liquidity_signal = RANK(amihud)

    # 3. Abnormal Volume: Captures institutional conviction/flow
    # Normalizing volume against a 60-day EMA to identify sentiment spikes
    vol_ema = EMA(volume, 60)
    abnormal_vol = volume / (vol_ema + 1e-9)

    # 4. Momentum Component
    # Residual-neutral trend component
    momentum = residual_ret.rolling(20).mean()

    # 5. Combined Mechanism
    # Combine momentum, liquidity signal, and abnormal volume using ZSCORE
    # Normalization ensures stable aggregation regardless of component scales
    raw_signal = ZSCORE(momentum) * ZSCORE(abnormal_vol) * liquidity_signal

    # 6. Turnover reduction via DECAYLINEAR
    # Higher memory smoothing to satisfy autocorrelation gates and minimize churn
    smoothed_signal = DECAYLINEAR(raw_signal, 40)

    return ZSCORE(smoothed_signal)