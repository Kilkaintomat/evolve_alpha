from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack pricing and volume data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    prev_close = close.shift(1)
    open_price = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Structural Beta-residual Alpha (252-day) to isolate idiosyncratic skill
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Lead-lag: Cross-sectional correlation with lagged market return
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 60)

    # 3. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
    trend_consistency = RSQUARE_T(close, 60) / (parkinson + 1e-9)

    # 4. Intraday Gap: Microstructure capture (Open vs Previous Close)
    gap = np.log(open_price / (prev_close + 1e-9))
    gap_signal = ZSCORE(gap)

    # 5. Continuous Regime Filter: Tanh-scaled trend strength
    mkt_ema_f = EMA(mkt_ret, 60)
    mkt_ema_s = EMA(mkt_ret, 252)
    regime_strength = (mkt_ema_f - mkt_ema_s) / (TS_STD(mkt_ret, 60) + 1e-9)
    regime_mask = np.tanh(regime_strength * 3.0)

    # 6. Alpha Synthesis: combine idiosyncratic, lead-lag, trend quality, and gap
    raw_signal = (0.3 * RANK(idiosyncratic_ret) + 
                  0.25 * RANK(lead_lag) + 
                  0.25 * RANK(trend_consistency) + 
                  0.2 * RANK(gap_signal))

    # 7. Smoothing to lower turnover and volatility-scaling for risk management
    sig_smoothed = DECAYLINEAR(raw_signal, 120)
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
    
    # Final signal adjusted by volatility and regime mask
    final_signal = sig_smoothed * regime_mask * vol_scaling

    return RANK(final_signal)