from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD, TS_CORR, SIGNEDPOWER, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack pricing and volume data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Structural Beta-residual Alpha (252-day) to capture idiosyncratic performance
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Lead-lag: Cross-sectional correlation with lagged market return
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 60)

    # 3. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 4. Overnight Alpha: Information diffusion in open gaps to capture microstructure anomalies
    gap = np.log(o / (c.shift(1) + 1e-9))

    # 5. Continuous Regime Filter: Using scaled trend strength to adapt to market conditions
    mkt_ema_f = EMA(mkt_ret, 60)
    mkt_ema_s = EMA(mkt_ret, 252)
    regime_strength = (mkt_ema_f - mkt_ema_s) / (TS_STD(mkt_ret, 60) + 1e-9)
    regime_mask = np.tanh(regime_strength * 2.0) # Softened filter for better transition handling

    # 6. Volatility-Scaling Term: Penalize high-volatility regimes to improve Martin ratio
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)

    # 7. Alpha Synthesis: Combine structural, lead-lag, trend quality, gap, and vol-scaling
    raw_signal = (0.3 * RANK(idiosyncratic_ret) + 
                  0.2 * RANK(lead_lag) + 
                  0.2 * RANK(trend_consistency) + 
                  0.2 * RANK(gap)) * RANK(vol_scaling)

    # 8. Smoothing: Adjusted decay windows to balance turnover costs and information horizon
    sig_core = DECAYLINEAR(raw_signal, 120)
    sig_trend = DECAYLINEAR(raw_signal, 60)
    smoothed_signal = 0.6 * sig_core + 0.4 * sig_trend
    
    # Apply continuous regime mask
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)