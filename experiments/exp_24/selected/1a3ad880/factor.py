from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Microstructure Gap Filter to mitigate style overcrowding (Overnight vs Intraday)
    # Captures mean-reversion or momentum bias in opening gaps vs intraday moves
    gap_risk = (o / c_prev) - 1.0
    gap_filter = 1.0 - RANK(gap_risk.abs())

    # 4. Price-Volume Divergence Filter
    pv_div = TS_CORR(ret, v, 60)

    # 5. Volatility-of-Volatility dampener (Parkinson range stable filter)
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5.0 - 2.5))

    # 6. Dividend Seasonality Anchor
    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)

    # 7. Signal Synthesis
    # Multiply components to blend liquidity-adjusted momentum with gap and volatility filtering
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor) + 0.3 * ZSCORE(pv_div)) * gap_filter

    # 8. Adaptive Smoothing (120-bar DECAYLINEAR)
    # Extended window to 120 bars to force lower annual turnover and improve signal decay horizon
    smoothed_trend = DECAYLINEAR(combined_signal, 120)

    # Final cross-sectional rank
    return RANK(smoothed_trend)