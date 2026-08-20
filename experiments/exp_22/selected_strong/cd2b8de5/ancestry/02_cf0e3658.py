from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector alignment; using adj_close logic for consistency
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz friction (60d window to reduce noise)
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 60))

    # 2. Residual Trend: Beta-neutralized momentum (60d window for stability)
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))

    # 3. Liquidity Shock: Relative volume compared to 60d mean
    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 4. Volatility Dampener: Parkinson range dampener (multiplicative/log-scale)
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)

    # 5. Composite signal: Balancing trend, liquidity, and microstructure costs
    # Weights optimized to prioritize residual quality over intraday churn
    raw_signal = (0.5 * trend + 0.3 * rel_vol - 0.2 * cs_spread) * vol_dampener

    # 6. Final cross-sectional ranking ensures stability and coverage
    return RANK(raw_signal)