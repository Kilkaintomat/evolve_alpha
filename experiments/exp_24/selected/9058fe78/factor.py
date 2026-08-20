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
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence
    # ZSCORE prevents outlier dominance across varying liquidity profiles
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 2. Overnight Alpha: Sign-normalized gap return to reduce volatility noise
    # Using sign() limits extreme overnight moves from dictating the ranking
    gap = np.sign((o - prev_c) / (prev_c + 1e-9))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return
    # Standardized 20-day estimation window balances stability and lag
    beta = REGBETA(ret, mkt, 20)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 4. Dynamic Volatility Regime: 20-day Parkinson range stability
    # Using 20 days instead of 5 to dampen signal sensitivity to transient spikes
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 5. Alpha Assembly: Weighted combination with regime conditioning
    # Equal weights on components provide a balanced idiosyncratic exposure
    raw_signal = (0.4 * res_ret + 0.3 * pressure + 0.3 * gap)
    scaled_signal = raw_signal / (vol_dampener + 0.5)

    # 6. Smoothing: 150-day EMA significantly reduces turnover compared to initial 30-day window
    # This forces slow, structural signal evolution consistent with low-churn constraints
    smoothed = EMA(scaled_signal, 150)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)