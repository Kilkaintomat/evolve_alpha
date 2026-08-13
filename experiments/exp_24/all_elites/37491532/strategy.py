from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD, TS_CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Structural Beta-residual Alpha (252-day) - capture idiosyncratic skill
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Lead-lag: Cross-sectional correlation with lagged market return
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 60)

    # 3. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 4. Microstructure: Amihud liquidity proxy for reversal filtering
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).mean()
    
    # 5. Continuous Regime Filter: Using trend strength to adapt to market conditions
    mkt_ema_f = EMA(mkt_ret, 60)
    mkt_ema_s = EMA(mkt_ret, 252)
    regime_strength = (mkt_ema_f - mkt_ema_s) / (TS_STD(mkt_ret, 60) + 1e-9)
    regime_mask = np.tanh(regime_strength * 2.0)

    # 6. Volatility-Scaling Term: Penalize high-volatility regimes to improve Martin ratio
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)

    # 7. Alpha Synthesis: Combine signals without premature ranking to preserve scale integrity
    # Incorporating Amihud as a negative reversal factor
    raw_signal = (0.25 * ZSCORE(idiosyncratic_ret) + 
                  0.20 * ZSCORE(lead_lag) + 
                  0.20 * ZSCORE(trend_consistency) - 
                  0.15 * ZSCORE(amihud)) * vol_scaling

    # 8. Smoothing: Extended decay windows to reduce churn and improve turnover regularizer score
    sig_core = DECAYLINEAR(raw_signal, 252)
    sig_trend = DECAYLINEAR(raw_signal, 120)
    smoothed_signal = 0.6 * sig_core + 0.4 * sig_trend
    
    # Apply continuous regime mask
    final_signal = smoothed_signal * regime_mask

    # Final cross-sectional ranking
    return RANK(final_signal)