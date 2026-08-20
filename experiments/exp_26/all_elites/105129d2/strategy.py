from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, SHIFT, REGBETA, ZSCORE, TS_CORR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and shift to ensure point-in-time adherence
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Beta-residualized momentum to isolate idiosyncratic movement
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret
    mom_factor = ZSCORE(TS_MEAN(res_ret, 60)) # Normalize momentum
    
    # 2. Microstructure component: VWAP-to-close lead-lag relationship
    # Measures institutional pressure over a shorter, more responsive window
    micro_factor = ZSCORE(TS_CORR(vwap, SHIFT(close, 1), 60))
    
    # 3. Combine components and apply macro-regime modulation
    # USDRUB trend captures FX-sensitive regimes in the Russian market
    fx_trend = SIGN(usdrub / usdrub.shift(20) - 1)
    signal = (mom_factor + micro_factor) * fx_trend
    
    # Return final ZSCORE to maintain cross-sectional consistency
    return ZSCORE(signal)