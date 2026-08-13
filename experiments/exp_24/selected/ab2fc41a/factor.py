from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence
    # RANK ensures cross-sectional stability across regimes
    pressure = RANK((c - vw) / (c + 1e-9))

    # 2. Overnight Alpha: Log-gap captured as rank anomaly
    gap = RANK(np.log(o / (prev_c + 1e-9)))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return
    # 60-day window for more stable beta estimation and reduced turnover
    beta = REGBETA(ret, mkt, 60)
    res_ret = RANK(ret - beta.shift(1) * mkt)

    # 4. Lead-Lag Alpha: Cross-sectional sensitivity to market move
    # Measures stock return correlation with lagged market return
    lead_lag = RANK(TS_CORR(ret, mkt.shift(1), 20))

    # 5. Dynamic Volatility Regime: 20-day range-based dampener
    # Parkinson volatility scaled by 60d mean to normalize against long-term regime
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 6. Alpha Assembly: Weighted combination of independent components
    # Equal weighting of rank-normalized signals for robustness
    raw_signal = (0.3 * res_ret + 0.3 * pressure + 0.2 * gap + 0.2 * lead_lag)
    scaled_signal = raw_signal / (vol_dampener + 0.5)

    # 7. Smoothing: DECAYLINEAR provides faster reaction to recent information than simple EMA
    # Window of 60 days provides a balance between persistence and turnover
    smoothed = DECAYLINEAR(scaled_signal, 60)

    # Final cross-sectional rank for long-only participation
    return RANK(smoothed)