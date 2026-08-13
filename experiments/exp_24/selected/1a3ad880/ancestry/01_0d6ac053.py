from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T, QUANTILE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs (begin x secid)
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    
    # 1. Responsive Beta-neutralization (30-day EWM to capture regime shifts)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    tr_med = tr.rolling(60).median() + 1e-9
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(tr / tr_med))

    # 3. Dynamic Volatility Regime Gating (Parkinson range percentiles)
    # Suppress signal when volatility is in the top decile of its 252-day range
    parkinson = np.log(h / (l + 1e-9))**2
    p_rank = parkinson.rolling(252).apply(lambda x: pd.Series(x).rank(pct=True).iloc[-1], raw=False)
    vol_dampener = (p_rank < 0.9).astype(float)

    # 4. Trend Quality Filter (R-squared of 60-day return path)
    # Only trade stocks exhibiting consistent directional momentum
    trend_qual = RSQUARE_T(ret, 60)

    # 5. Signal Synthesis with Regime Gating
    # Multiply by vol_dampener to zero out high-vol periods; use trend_qual for quality
    combined_signal = amihud_score * vol_dampener * (0.5 + 0.5 * trend_qual)

    # 6. Adaptive Smoothing (60-bar EMA)
    # Reduced window to improve responsiveness to short-term idiosyncratic signals
    smoothed_trend = EMA(combined_signal, 60)

    # Return final rank for long-only participation
    return RANK(smoothed_trend)