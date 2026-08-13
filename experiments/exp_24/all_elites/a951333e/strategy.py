from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core pricing and microstructure inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight Gap: Normalized signal to capture daily shocks
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.98, 1.02)))

    # 2. Path Quality: Hybrid trend consistency vs Parkinson volatility
    # 120-day trend window captures longer-term structural momentum
    log_range = np.log((high / (low + 1e-9)).clip(1, 5))**2
    parkinson = log_range.rolling(60).mean() 
    trend_consistency = RANK(RSQUARE_T(c, 120) / (parkinson + 1e-9))
    reversal_signal = RANK(-ret.rolling(20).mean()) # Short-term mean reversion

    # 3. Robust Liquidity: Rank-based Amihud proxy to avoid outliers
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).mean()
    liquidity_filter = RANK(-amihud) 

    # 4. Intraday Reversal: VWAP vs Close deviation
    vwap_deviation = RANK((vwap - c) / (c + 1e-9))

    # 5. Macro-Regime Mask: Replace noisy mkt_ret with USDRUB vol stability filter
    # This stabilizes the factor during periods of FX/Macro stress
    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
    regime_mask = RANK(1.0 / fx_vol)

    # 6. Signal Synthesis: Weighted combination of short and long horizon factors
    raw_signal = (0.2 * trend_consistency + 
                  0.25 * overnight_gap + 
                  0.25 * liquidity_filter + 
                  0.15 * vwap_deviation + 
                  0.15 * reversal_signal)

    # 7. Adaptive Smoothing: Increased DECAYLINEAR to 200 to reduce Turnover churn
    smoothed_signal = DECAYLINEAR(raw_signal, 200) * regime_mask

    # 8. Volatility adjustment: Standardize the final rank-space signal
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Return final cross-sectional rank
    return RANK(final_signal)