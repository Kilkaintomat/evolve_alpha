from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    o = panel['open'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic component to decorrelate from market momentum
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Corwin-Schultz spread normalized by ZSCORE
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = ZSCORE(hl_ratio.rolling(60).mean())

    # 3. Institutional Flow: Abnormal turnover
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)

    # 4. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)

    # 5. Overnight Alpha: Information diffusion in open gaps
    gap = np.log(o / (c.shift(1) + 1e-9))

    # 6. Dynamic Macro-Conditioned Regime Filter
    # Normalize the spread by rolling volatility to ensure robustness during regime shifts
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    vol_norm = TS_STD(mkt_ret, 60) + 1e-9
    # Add USDRUB trend as macro interaction
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1
    regime_mask = np.tanh(3.0 * (mkt_ema_fast - mkt_ema_slow) / vol_norm) * (1 + 0.5 * usdrub_trend)

    # 7. Raw Alpha Construction
    raw_signal = (-0.3 * cs_spread - 0.3 * RANK(abnormal_turnover) + 
                  0.2 * RANK(trend_consistency) + 0.2 * RANK(gap) + 0.2 * RANK(idiosyncratic_ret))
    raw_signal = raw_signal * regime_mask

    # 8. Optimized Blending: Increased windows to 60/120 to reduce turnover costs
    sig_fast = DECAYLINEAR(raw_signal, 60)
    sig_slow = DECAYLINEAR(raw_signal, 120)
    smoothed_signal = 0.6 * sig_fast + 0.4 * sig_slow

    # Return final rank
    return RANK(smoothed_signal)