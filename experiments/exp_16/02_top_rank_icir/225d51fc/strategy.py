from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SLOPE_T, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data; 63-bar window aligns with robust quarterly institutional cycles
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Idiosyncratic component: Beta-residualized return (63 bars)
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    resid_z = ZSCORE(resid_ret)
    
    # 2. Volume-liquidity component: Relative volume trend
    # Damped log-ratio provides better stability than linear ratios
    vol_ma = EMA(vol, 63)
    liq_pressure = np.log(vol / (vol_ma + 1e-12))
    liq_z = ZSCORE(liq_pressure)
    
    # 3. Trend quality: SLOPE_T / TS_STD (63 bars) for R^2-like path conviction
    # Using 63 bars aligns with institutional cycles and reduces noisy signals
    conviction = SLOPE_T(resid_ret, 63) / (TS_STD(resid_ret, 63) + 1e-12)
    conv_z = ZSCORE(conviction.fillna(0))
    
    # 4. Additive ensemble to reduce multiplicative noise
    # Each component is normalized via ZSCORE to prevent outlier dominance
    raw_signal = resid_z + liq_z + conv_z
    
    # 5. EMA smoother to enforce persistent, slow rank evolution
    # Reducing window to 60 bars balances regime responsiveness with turnover constraints
    smoothed_signal = EMA(raw_signal, 60)
    
    # 6. Final rank ensures uniform, stable book construction
    return RANK(smoothed_signal)