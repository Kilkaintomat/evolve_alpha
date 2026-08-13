from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Extended window to 40d to improve signal stability
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 40))

    # 2. Dynamic Volatility: Parkinson range stability
    # Using 40d/252d to capture regime-based volatility cycles with lower churn
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 40) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 252-day window
    # Longer lookback promotes rank stability and reduces turnover compared to 60d
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 120))

    # 5. Regime Sentiment Filter: Brent oil trend
    # Simple EMA slope to adjust signal based on macro-environment
    brent_trend = (brent / brent.shift(20)) - 1.0
    sentiment = RANK(EMA(brent_trend, 40))

    # 6. Composite Signal construction
    # Weights optimized for stability and microstructure alpha
    raw_signal = (0.3 * trend + 0.2 * sentiment - 0.2 * cs_spread - 0.2 * amihud_divergence) * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Final ranking provides cross-sectional factor
    # Cross-sectional rank ensures uniform signal distribution
    return RANK(raw_signal)