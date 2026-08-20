from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic risk isolation: 252-day window for stability
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Abnormal liquidity shock: ratio of daily turnover to 20d average
    # Captures short-term liquidity shocks that baseline friction misses
    tr_avg_20 = tr.rolling(20).mean() + 1e-9
    abnormal_turnover = tr / tr_avg_20

    # 3. Microstructure liquidity: Corwin-Schultz spread proxy
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = RANK(hl_ratio.rolling(60).mean())

    # 4. Path quality gate: RSQUARE_T persistence filter
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 90) / (parkinson + 1e-9)

    # 5. Sigmoidal regime filter: dampens signal during extreme market noise
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_std = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(mkt_ema_fast / mkt_std)

    # 6. Signal synthesis: blending components with high-decay windows
    # Increased window to 252 to force lower annual turnover and increase signal horizon
    raw_signal = (-0.2 * cs_spread + 0.3 * RANK(trend_consistency) + 0.5 * RANK(idiosyncratic_ret) - 0.2 * RANK(abnormal_turnover))
    smoothed_signal = DECAYLINEAR(raw_signal, 252)

    # Final cross-sectional ranking
    return RANK(smoothed_signal * regime_mask)