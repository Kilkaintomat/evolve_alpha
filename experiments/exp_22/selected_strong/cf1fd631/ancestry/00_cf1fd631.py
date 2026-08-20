from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz friction (252d for stability)
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Dynamic Volatility: Parkinson range scaling (126/252 ratio)
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 126) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum (126d window for faster response)
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Mechanism Expansion: Overnight gap captures idiosyncratic intraday open drift
    gap = RANK(o / c.shift(1) - 1.0)

    # 5. Macro-Tilt: USDRUB trend to capture regime shifts in ruble-denominated assets
    usd_delta = RANK(usdrub / usdrub.shift(20) - 1.0)

    # 6. Composite Signal: Balancing momentum, friction, and macro-idiosyncrasies
    # Weights selected to emphasize trend and macro signals over friction
    raw_signal = (0.4 * trend + 0.3 * usd_delta + 0.2 * gap - 0.1 * cs_spread) / (vol_term.pow(0.2) + 1e-9)

    # 7. Final ranking with DECAYLINEAR to smooth signal and reduce churn
    return RANK(DECAYLINEAR(raw_signal, 20))