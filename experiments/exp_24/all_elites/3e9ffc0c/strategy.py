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
    brent = panel['brent'].unstack('secid')

    # 1. Idiosyncratic component to decorrelate from market momentum
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Corwin-Schultz spread normalized by ZSCORE
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = ZSCORE(hl_ratio.rolling(60).mean())

    # 3. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    vol_of_vol = parkinson.rolling(20).std() # New: Vol-of-vol for tail robustness
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)

    # 4. Overnight Alpha: Information diffusion in open gaps (isolated)
    gap = np.log(o / (c.shift(1) + 1e-9))

    # 5. Dynamic Macro-Conditioned Regime Filter
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    vol_norm = TS_STD(mkt_ret, 60) + 1e-9
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1
    brent_trend = (brent / brent.shift(20)) - 1 # New: Macro context
    regime_mask = np.tanh(2.5 * (mkt_ema_fast - mkt_ema_slow) / vol_norm) * (1 + 0.3 * usdrub_trend + 0.3 * brent_trend)

    # 6. Raw Alpha Construction
    # Blending components with volatility-of-volatility suppression
    raw_signal = (-0.3 * cs_spread + 0.2 * RANK(trend_consistency) + 0.2 * RANK(idiosyncratic_ret)) * (1.0 / (1.0 + ZSCORE(vol_of_vol)))
    gap_signal = RANK(gap)

    # 7. Optimized Blending: Dual-decay streams
    # Faster decay for gap, slower for fundamental/trend signals
    sig_core = DECAYLINEAR(raw_signal, 120)
    sig_gap = DECAYLINEAR(gap_signal, 30) 
    smoothed_signal = 0.7 * sig_core + 0.3 * sig_gap
    
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)