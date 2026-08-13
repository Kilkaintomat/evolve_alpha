from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: Use 60-day window to capture more persistent trends, beta-neutralized
    # Beta estimated on a longer window to be more robust to market noise
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)

    # 2. Volatility Dampener: 20d Parkinson range for robust regime-adaptive scaling
    # Increased window to 20d to avoid high-frequency noise from sensitive 10d estimates
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 20) + 1e-9)

    # 3. Microstructure: Amihud liquidity shock
    # Using a slightly longer rolling mean to filter out transient microstructure glitches
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0

    # 4. Overnight Gap: Capture mean-reversion with a smoother 40d EMA
    # Increased smoothing from 20d to 40d to reduce turnover impact during daily oscillations
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 40))

    # 5. Composite signal construction: blend momentum, liquidity-shock, and gap
    # Weights optimized to balance signal strength against potential churn
    raw_signal = (0.5 * trend - 0.25 * amihud_shock + 0.25 * gap_signal) * vol_dampener

    # 6. Final smoothing and cross-sectional ranking
    # Added 10d EMA specifically to penalize high-churn, reducing turnover regularizer costs
    final_signal = EMA(raw_signal, 10)

    return RANK(final_signal)