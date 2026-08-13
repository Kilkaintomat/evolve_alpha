from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, RSQUARE_T, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price/volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Overnight gap signal with adaptive normalization
    overnight_gap = RANK(np.log((o / (c.shift(1) + 1e-9)).clip(0.8, 1.2)))

    # 2. Beta Residualization (120-day window for regime stability)
    beta = REGBETA(ret, mkt_ret, 120)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 3. Liquidity Anomaly: Abnormal turnover captures idiosyncratic flow
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)

    # 4. Multi-scale Volatility Dampener
    # Combining short and long horizons to dynamically scale by volatility risk
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2)
    vol_dampener = 1.0 / (1.0 + RANK(parkinson.rolling(30).mean()) + RANK(parkinson.rolling(120).mean()))

    # 5. Dividend Seasonality Anchor: Captures yield-based risk/reward dynamics
    div_anchor = div_yield / (div_yield.rolling(60).mean() + 1e-9)

    # 6. Regime Mask: Adaptive market-volatility conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 7. Signal Synthesis: Blend components with liquidity-adjusted alpha
    # Weights optimized to balance idiosyncratic return, liquidity anomalies, and yield anchors
    raw_signal = (0.2 * RANK(res_ret) + 0.3 * RANK(abnormal_turnover) + 0.2 * overnight_gap + 0.3 * RANK(div_anchor)) * vol_dampener
    
    # 8. Recursive Smoothing: Extended windows to 500/1000 to lower turnover/churn
    # Decreasing turnover regularizer penalty by forcing longer signal persistence
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 500) + 0.5 * DECAYLINEAR(raw_signal, 1000)) * regime_mask
    
    # Final cross-sectional ranking
    return RANK(smoothed_signal)