from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence
    # ZSCORE prevents outlier dominance across varying liquidity profiles
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 2. Overnight Alpha: ZSCORE of gap return to better capture magnitude of overnight moves
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return with 60-day window
    # Extended window improves stability compared to the 20-day variant
    beta = REGBETA(ret, mkt, 60)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 4. Liquidity Measure: Amihud-style cost dampener (Return / Value turnover)
    # Normalizing alpha by potential execution costs avoids illiquid traps
    amihud = (ret.abs() / (val + 1e-6)).rolling(20, min_periods=5).mean()
    liq_adj = 1.0 / (1.0 + RANK(amihud))

    # 5. Dynamic Volatility Regime: 20-day Parkinson range stability
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 6. Alpha Assembly: Weighted combination with liquidity and volatility conditioning
    raw_signal = (0.5 * res_ret + 0.3 * pressure + 0.2 * gap)
    scaled_signal = (raw_signal / (vol_dampener + 0.5)) * liq_adj

    # 7. Smoothing: 90-day EMA provides a balanced response speed
    # Faster than 150-day window to improve responsiveness while staying low-churn
    smoothed = EMA(scaled_signal, 90)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)