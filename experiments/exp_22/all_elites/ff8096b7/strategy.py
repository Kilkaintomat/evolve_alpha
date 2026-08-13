from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Unstacking ensures clean alignment for vectorized operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Increased lookback to 252d to dampen noise and reduce turnover
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Dynamic Volatility: Parkinson range stability
    # Normalized by 252d baseline to capture long-term structural regime cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 252-day window
    # Long lookback promotes rank stability and reduces turnover impact
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    # Using 252d mean baseline to capture structural institutional pressure
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 252))

    # 5. Composite signal construction
    # Weights adjusted to penalize liquidity divergence and microstructure friction
    raw_signal = (0.4 * trend - 0.3 * cs_spread - 0.3 * amihud_diverg) / (vol_term.pow(0.25) + 1e-9)

    # 6. Sector-Neutralization-like Rank:
    # Using standard ranking across the full universe as a proxy for cross-sectional spread
    # Applying rank reduces the impact of outliers and ensures a uniform distribution
    final_rank = RANK(raw_signal)

    # Final return of the rank matrix
    return final_rank