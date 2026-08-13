from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, REGBETA, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary fields for multi-component signal generation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Capture overnight information gap to diversify signal sources
    gap = (o / c.shift(1)) - 1.0
    
    # 2. Institutional pressure: VWAP deviation captures execution-driven mean reversion
    vwap_dev = (c / (vwap + 1e-9)) - 1.0

    # 3. Beta-neutralize returns to focus on idiosyncratic skill
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 4. Integrate components with decay smoothing to stabilize signal turnover
    # Using DECAYLINEAR(20) reduces sensitivity to high-frequency noise
    raw_signal = -1.0 * vwap_dev * DECAYLINEAR(res_ret, 20) + 0.5 * gap

    # 5. Structural liquidity filter: Normalize signal by Amihud to avoid noise spikes
    # abs(ret)/value is a standard proxy for price impact/liquidity
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liquid_signal = raw_signal * (1.0 / (1.0 + RANK(amihud)))

    # 6. Parkinson volatility scaling to penalize low-quality, high-volatility breakouts
    # Extended window to 60 bars to reduce rank churn
    parkinson = (h / (l + 1e-9)).rolling(60).apply(lambda x: (np.mean(np.log(x)**2))**0.5)
    
    final_factor = liquid_signal / (parkinson.replace(0, 1e-9))

    # Return final cross-sectional rank
    return RANK(final_factor)