from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional calculation
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day window for regime awareness)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity-adjusted momentum: Amihud score scaled by relative turnover
    tr_med = tr.rolling(60).median() + 1e-9
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(tr / tr_med))

    # 3. Dynamic Volatility Regime Gating: 40-day rolling Parkinson rank
    # Using a 40-day window enables responsiveness to recent volatility clustering
    parkinson = np.log(h / (l + 1e-9))**2
    p_rank = parkinson.rolling(40).apply(lambda x: pd.Series(x).rank(pct=True).iloc[-1], raw=False)
    vol_dampener = (p_rank < 0.9).astype(float)

    # 4. Trend Quality Filter: Using RSQUARE_T to ensure signals have directional consistency
    trend_qual = RSQUARE_T(ret, 60)

    # 5. Signal Synthesis: Combining alpha and filtering logic
    raw_signal = amihud_score * vol_dampener * (0.5 + 0.5 * trend_qual)

    # 6. Adaptive Multi-Decay Smoothing: Mixing long and short EMA windows
    # 120-bar EMA provides anchor for low-turnover, 30-bar EMA catches fast microstructure info
    sig_core = EMA(raw_signal, 120)
    sig_fast = EMA(raw_signal, 30)
    smoothed_trend = 0.7 * sig_core + 0.3 * sig_fast

    # Return the rank of the synthesized, smoothed signal
    return RANK(smoothed_trend)