from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, TS_CORR, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dividend = panel['dividend'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Liquidity leakage: Price-Volume divergence proxy
    # Captures execution pressure not fully explained by absolute volume
    p_v_corr = TS_CORR(ret, v, 20)
    
    # 4. Volatility-of-Volatility dampener (Parkinson range stable filter)
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))

    # 5. Seasonal Dividend Anchor: Capture annual payout cycles
    # Using 252-day sum instead of mean to better match dividend frequency
    div_anchor = TS_SUM(dividend, 252) / (c + 1e-9)

    # 6. Signal Synthesis: Incorporating leakage proxy and seasonal yield
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor) - 0.2 * RANK(p_v_corr))

    # 7. Adaptive Smoothing (90-bar EMA) to reduce turnover
    # Increased window to 90 to lower signal jitter and penalty
    smoothed_trend = EMA(combined_signal, 90)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)