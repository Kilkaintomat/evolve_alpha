from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, DECAYLINEAR, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for per-security operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Decompose returns to isolate intraday momentum vs overnight gap
    # Overnight gap captures news reactions, intraday captures active session momentum
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    
    # 2. Volume-weighted trend conviction
    # Correlation between price and volume identifies institutional participation
    conviction = CORR(intraday, v, 20)
    raw_mom = (intraday + overnight) * conviction

    # 3. Liquidity conditioning using median Amihud ratio
    # Inverse rank scaling penalizes names with high price impact per unit volume
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_tilt = 1.0 / (1.0 + RANK(amihud))

    # 4. Signal synthesis with decay smoothing
    # DECAYLINEAR(40) balances signal persistence with responsiveness
    signal = DECAYLINEAR(raw_mom * liq_tilt, 40)
    
    # 5. Beta-Neutralization
    # Removes market directionality to isolate idiosyncratic performance
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Volatility-relative scaling
    # TS_RANK(252) normalizing market volatility ensures consistent risk-adjusted weighting
    vol_gate = 1.0 / (1.0 + TS_RANK(TS_STD(mkt, 20), 252))
    final_alpha = neutral_alpha * vol_gate
    
    # Cross-sectional ZSCORE for stable ranking in long-short book
    return ZSCORE(final_alpha)