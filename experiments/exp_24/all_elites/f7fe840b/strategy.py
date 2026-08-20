from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD, TS_CORR, SIGNEDPOWER, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    o = panel['open'].unstack('secid')

    # 1. Structural Beta-residual Alpha (252-day)
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Lead-lag: Cross-sectional correlation with lagged market return
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 60)

    # 3. Overnight Gap Reversal: capture microstructure discovery
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_alpha = -ZSCORE(gap)

    # 4. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 5. Liquidity friction term using vol-scaled price impact
    liquidity_friction = SIGNEDPOWER(ZSCORE(1.0 / (vol + 1e-9)), 2)

    # 6. Continuous Regime Filter: Softened tanh filter to avoid binary flipping
    mkt_ema_f = EMA(mkt_ret, 60)
    mkt_ema_s = EMA(mkt_ret, 252)
    regime_strength = (mkt_ema_f - mkt_ema_s) / (TS_STD(mkt_ret, 60) + 1e-9)
    regime_mask = np.tanh(regime_strength * 2.0) # Softened for better transition exposure

    # 7. Alpha Synthesis: combined idiosyncratic, lead-lag, trend quality, liquidity, and gap alpha
    raw_signal = (0.30 * RANK(idiosyncratic_ret) + 
                  0.20 * RANK(lead_lag) + 
                  0.20 * RANK(trend_consistency) + 
                  0.20 * RANK(gap_alpha) -
                  0.10 * RANK(liquidity_friction))

    # 8. Reduced decay windows (252/126) to improve signal persistence and response
    sig_core = DECAYLINEAR(raw_signal, 252)
    sig_trend = DECAYLINEAR(raw_signal, 126)
    smoothed_signal = 0.6 * sig_core + 0.4 * sig_trend
    
    # Final signal generation
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)