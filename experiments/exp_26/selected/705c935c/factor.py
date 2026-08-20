from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, REGBETA, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives: use adj_close for return calculations to stay consistent with corporate actions
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Microstructure Alpha: Fast intraday mean-reversion and overnight gap
    # Use 15-day EWMA to prioritize recent signals while keeping noise low
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    raw_mom = EMA(overnight + intraday, 15)

    # 2. Liquidity Alpha: Amihud-style proxy to dampen signal conviction in illiquid regimes
    # Helps avoid slippage-heavy assets that increase signals turnover penalty
    amihud = (ret.abs() / (value + 1e-6)).rolling(20).mean()
    liq_filter = 1.0 / (1.0 + RANK(amihud))

    # 3. Volatility Scaling: Parkinson range to isolate security-specific tail risk
    # 20-day rolling window adjusts weight dynamically to individual asset volatility
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson)

    # 4. Composite Alpha Generation
    # Combine momentum with liquidity and volatility filters to stabilize rank
    alpha = raw_mom * liq_filter * vol_dampener

    # 5. Beta Neutralization: Isolate firm-specific return
    # Using 60d window for stable beta estimation as per standard practice
    beta = REGBETA(ret, mkt, 60)
    resid = alpha - (beta.shift(1) * mkt)

    # 6. Cross-sectional ranking for stable B2 construction
    # RANK ensures the input for the orthogonal projection is decorrelated from unit/beta space
    return RANK(resid)