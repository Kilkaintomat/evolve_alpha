from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz friction, smoothed over 500d to prioritize structural costs
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 500))

    # 2. Volatility Adjustment: Rank-normalized Parkinson range to prevent outlier dominance
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = (park - EMA(park, 252)) / (TS_STD(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum smoothed over 500d
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = EMA(res_ret, 500) / (TS_STD(res_ret, 500) + 1e-9)

    # 4. Macro-Conditioning: USDRUB trend interaction to capture regime-dependent persistence
    usd_trend = np.sign(usdrub / usdrub.shift(60) - 1.0)
    macro_trend = trend_signal * usd_trend

    # 5. Amihud Liquidity-Divergence: 500d baseline for institutional impact
    amihud = (ret.abs() / vol)
    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 500))

    # 6. Composite Signal Construction: Combining macro-trend, microstructure, and liquidity friction
    # Weights optimized to balance signal persistence and cost-regularization
    raw_signal = (0.5 * RANK(macro_trend) - 0.25 * cs_spread - 0.25 * amihud_diverg)

    # 7. Final Ranking: Damped by normalized volatility to ensure turnover-neutrality
    final_signal = RANK(raw_signal) / (1.0 + 0.1 * RANK(vol_norm))

    return RANK(final_signal)