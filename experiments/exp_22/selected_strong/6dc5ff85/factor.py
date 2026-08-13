from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional alignment
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Robust Volatility scaling: Garman-Klass estimator is more stable than Parkinson
    gk_vol = (0.5 * np.log(h / l.replace(0, 1e-9))**2) - ((2.0 * np.log(2.0) - 1.0) * np.log(c / o.replace(0, 1e-9))**2)
    vol_term = EMA(gk_vol, 20) / (EMA(gk_vol, 126) + 1e-9)

    # 3. Residual Trend: Using 126d window to improve persistence and reduce churning
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Lottery Effect: Reduced weighting to mitigate recent instability
    lottery = RANK(TS_MAX(ret, 40))

    # 5. Vol-Volume Interaction: Style diversification with liquidity baseline
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal construction
    # Added dividend yield as a structural anchor for long-only portfolios
    raw_signal = (0.4 * trend + 0.2 * vol_int + 0.2 * RANK(div_yield) - 0.2 * cs_spread - 0.2 * lottery)
    final_signal = raw_signal * (1.0 / (vol_term.abs().pow(0.5) + 1e-9))

    # 7. Adaptive Ranking: Final rank produces the cross-sectional factor
    # Returning rank ensures the result is cross-sectionally robust
    return RANK(final_signal)