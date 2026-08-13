from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Idiosyncratic component: 252-day estimation for stability
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Corwin-Schultz spread proxy: 60-day mean ZSCORE to normalize impact
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = ZSCORE(hl_ratio.rolling(60).mean())

    # 3. Path Quality: Trend persistence normalized by Parkinson volatility
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    vol_of_vol = parkinson.rolling(20).std()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)

    # 4. Volume-Weighted Momentum: Replace gap signal with volume-weighted price trend to reduce noise
    momentum_weighted = (c / c.shift(20) - 1) * ZSCORE(vol.rolling(20).mean())

    # 5. Macro-Conditioned Regime Filter: Combined with 5-day lagged market response
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    vol_norm = TS_STD(mkt_ret, 60) + 1e-9
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1
    brent_trend = (brent / brent.shift(20)) - 1
    lag_mkt = mkt_ret.shift(5) 
    regime_mask = np.tanh(2.5 * (mkt_ema_fast - mkt_ema_slow) / vol_norm) * (1 + 0.3 * (usdrub_trend + brent_trend)) * np.sign(lag_mkt.rolling(5).mean() + 1e-9)

    # 6. Raw Alpha Construction: Additive ranking to prevent component dilution
    raw_signal = (-0.3 * cs_spread + 0.2 * RANK(trend_consistency) + 0.2 * RANK(idiosyncratic_ret)) / (1.0 + ZSCORE(vol_of_vol))
    mom_signal = RANK(momentum_weighted)

    # 7. Optimized Smoothing: EMA(200/60) to curb excessive turnover
    sig_core = EMA(raw_signal, 200) # Increased window to reduce churn
    sig_mom = EMA(mom_signal, 60) # Longer smoothing for stability
    smoothed_signal = 0.7 * sig_core + 0.3 * sig_mom
    
    # Final signal constrained by macro regime mask
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)