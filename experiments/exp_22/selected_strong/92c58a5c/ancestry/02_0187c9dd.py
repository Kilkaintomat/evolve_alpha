from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)

    # 3. Residual Trend Component: Beta-neutralized momentum (120-day smoothing)
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 4. Liquidity Divergence: Identifying price impact anomalies smoothed for stability
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    liq_div = RANK(EMA(amihud - TS_MEAN(amihud, 60), 20))

    # 5. Overnight component: Gap signal with soft-capped volume filter to avoid spikes
    gap = (o / c.shift(1)) - 1.0
    vol_ratio_capped = np.tanh(vol / TS_MEAN(vol, 60))
    gap_signal = RANK(EMA(gap, 60)) * RANK(vol_ratio_capped)

    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
    usd_trend = RANK((usdrub / usdrub.shift(60)) - 1.0)

    # 7. Style Diversification: Incorporate dividend yield to reduce momentum crowding
    yield_signal = RANK(div_yield)

    # 8. Composite construction: Weighted ensemble with macro-interaction
    # Weights adjusted to favor more stable liquidity and macro components over crowded momentum
    raw_signal = (0.25 * trend_signal + 0.2 * gap_signal - 0.15 * cs_spread - 0.15 * liq_div + 0.1 * yield_signal + 0.15 * usd_trend) * vol_dampener

    # Final cross-sectional ranking
    return RANK(raw_signal)