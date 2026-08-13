from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Decomposition: Overnight vs Intraday
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    
    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 3. Volume-Conditioned Reversal
    rel_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
    reversal = -intraday * ZSCORE(rel_vol)

    # 4. Parkinson-Vol Scale for idiosyncratic risk dampening
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Liquidity: Amihud shock
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))
    
    # 6. Macro Filter: USDRUB 60-day trend scaling
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs())

    # 7. Dynamic Blending: Calculate cross-sectional variance to weight components by reliability
    components = [ZSCORE(trend), ZSCORE(reversal), ZSCORE(overnight), ZSCORE(liq_shock)]
    vars = [c.rolling(20).var() for c in components]
    inv_vars = [1.0 / (v + 1e-9) for v in vars]
    sum_inv_vars = sum(inv_vars)
    
    # Blend components dynamically based on inverse rolling variance
    raw_signal = sum([c * (iv / sum_inv_vars) for c, iv in zip(components, inv_vars)])
    raw_signal = raw_signal * vol_gate * macro_mod

    # 8. Smoothing: Shortened to 5-day EMA to reduce lag and improve alpha capture
    return RANK(EMA(raw_signal, 5))