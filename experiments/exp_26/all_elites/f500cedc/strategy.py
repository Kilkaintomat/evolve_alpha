from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_STD, RANK, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Improved Momentum Signal: Combined overnight and intraday components with volume conviction
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    pressure = (close / (vwap + 1e-9)) - 1.0
    # Using volume log-scaling to prevent outliers from distorting signal strength
    vol_conviction = LOG(volume / volume.rolling(60).median() + 1.0)
    raw_mom = (gap - 0.5 * pressure) * vol_conviction
    
    # 2. Dual-Layer Smoothing: Blend short-term signals with longer-term decay to reduce turnover
    # EMA 40 allows responsiveness, 120 adds persistence
    trend_signal = 0.6 * EMA(raw_mom, 40) + 0.4 * EMA(raw_mom, 120)

    # 3. Macro-Regime Dampening: Scale signal by 60-day volatility to avoid unstable regimes
    # Using USDRUB and MKT volatility to adjust signal exposure dynamically
    v_mkt = TS_STD(mkt, 60)
    v_fx = TS_STD(usdrub.pct_change(), 60)
    vol_gate = 1.0 / (1.0 + RANK(v_mkt + v_fx))
    
    # 4. Final Composite Signal Construction
    # Incorporating a lead-lag effect using lagged market return correlation
    lead_lag = CORR(ret, mkt.shift(1), 20)
    final_signal = trend_signal * vol_gate + 0.2 * lead_lag

    # Standardize cross-sectionally for stability
    return ZSCORE(final_signal)