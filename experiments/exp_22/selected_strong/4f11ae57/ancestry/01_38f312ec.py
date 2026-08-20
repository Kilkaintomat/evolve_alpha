from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, SLOPE_T, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Prepare inputs
    c = panel['adj_close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 2. Beta-residual momentum
    # Calculate trailing 250-bar beta to align with objective
    beta = REGBETA(r, mkt, 250)
    res_ret = r - beta * mkt
    # Use residual momentum to focus on idiosyncratic skill
    trend = SLOPE_T(res_ret.cumsum(), 30)

    # 3. Macro-tilt interaction
    # Multiply by USDRUB trend to capture regime-based performance
    macro_trend = SLOPE_T(usdrub, 20)
    macro_tilt = np.sign(macro_trend)

    # 4. Conviction: Abnormal volume rank
    # Relative ranking of volume is more robust to absolute scale shifts
    v_ema = EMA(v, 60)
    abnormal_v = RANK(v / v_ema.replace(0.0, np.nan))

    # 5. Volatility normalization
    # Use square root of range to dampen noise without losing signal
    range_vol = (h / l).rolling(20).mean()
    vol_dampener = np.sqrt(RANK(range_vol) + 1e-6)

    # 6. Composite Signal
    raw_signal = (trend * abnormal_v * macro_tilt) / vol_dampener

    # Return cross-sectional rank for uniform signal distribution
    return RANK(raw_signal)