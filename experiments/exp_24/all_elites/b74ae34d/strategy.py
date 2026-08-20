from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, TS_STD, TS_CORR, SIGNEDPOWER, TS_SKEW

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Structural Beta-residual Alpha (252-day for stability)
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Lead-lag: Cross-sectional correlation with lagged market return
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 60)

    # 3. Path Quality: Volatility-normalized trend persistence (robust floor)
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 4. Intraday Gap with liquidity-beta adjustment to capture friction
    # Adjusting for market turnover shock exposure
    gap = np.log(o / (c.shift(1) + 1e-9))
    liq_shock = REGBETA(ret, turnover, 60)
    gap_adj = gap * liq_shock

    # 5. Tail Risk Penalty: Using TS_SKEW to avoid assets with 'crashy' profiles
    tail_risk_penalty = TS_SKEW(ret, 60)

    # 6. Continuous Regime Filter: Soft tanh mask
    mkt_ema_f = EMA(mkt_ret, 60)
    mkt_ema_s = EMA(mkt_ret, 252)
    regime_mask = np.tanh(3.0 * (mkt_ema_f - mkt_ema_s))

    # 7. Alpha Synthesis: Combine components with tail risk penalty
    raw_signal = (0.3 * RANK(idiosyncratic_ret) + 
                  0.2 * RANK(lead_lag) + 
                  0.2 * RANK(trend_consistency) + 
                  0.15 * RANK(gap_adj) + 
                  0.15 * RANK(-tail_risk_penalty))

    # 8. Aggressive Smoothing: 252-day DECAYLINEAR to lower turnover
    # This forces a higher-autocorrelation, lower-churn ranking behavior
    smoothed_signal = DECAYLINEAR(raw_signal, 252)
    
    # Apply regime mask
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)