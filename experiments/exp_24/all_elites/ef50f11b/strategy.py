from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    o = panel['open'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Idiosyncratic component with 252-day beta to capture structural residuals
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Corwin-Schultz spread normalized by rolling mean to capture liquidity cost
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = ZSCORE(hl_ratio.rolling(60).mean())

    # 3. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)

    # 4. Macro-Conditioned Regime Filter: Linear trend scaling instead of Tanh saturation
    mkt_trend = (EMA(mkt_ret, 60) - EMA(mkt_ret, 252)) / (TS_STD(mkt_ret, 60) + 1e-9)
    usdrub_trend = (usdrub / usdrub.shift(60)) - 1
    brent_trend = (brent / brent.shift(60)) - 1
    regime_filter = mkt_trend * (1.0 + 0.2 * usdrub_trend + 0.2 * brent_trend)

    # 5. Raw Alpha Construction with 252-day volatility adjustment for stability
    vol_adj = 1.0 / (ret.rolling(252).std() + 1e-9)
    raw_signal = (-0.2 * cs_spread + 0.3 * RANK(trend_consistency) + 0.5 * RANK(idiosyncratic_ret)) * vol_adj
    
    # 6. Gap Signal with liquidity-weighting
    gap = np.log(o / (c.shift(1) + 1e-9))
    gap_signal = RANK(gap) * vol_adj

    # 7. Optimized Blending: Longer decay horizons to minimize turnover
    sig_core = DECAYLINEAR(raw_signal, 200)
    sig_gap = DECAYLINEAR(gap_signal, 60)
    combined = 0.8 * sig_core + 0.2 * sig_gap
    
    # Final signal adjusted by macro regime
    final_signal = combined * regime_filter

    return RANK(final_signal)