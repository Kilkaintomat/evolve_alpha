from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for wide-format operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Gap-Intraday Reversal (5-day window for stability)
    prev_c = c.shift(1)
    overnight_gap = np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05))
    intraday_ret = np.log((c / (o + 1e-9)).clip(0.95, 1.05))
    gap_signal = ZSCORE((overnight_gap * intraday_ret.shift(1)).rolling(5).mean())

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Microstructure: Amihud liquidity proxy
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()

    # 4. Lead-Lag mechanism: Beta-neutral residual interaction
    # Target market-beta lag anomaly via REGBETA residuals
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    lead_lag = RANK(resid_ret.rolling(20).corr(mkt_ret.shift(1)))

    # 5. Adaptive Regime Filter: Smoothed Market Momentum
    # Use EMA to stabilize signal during transitions and reduce volatility
    mkt_mom = EMA(mkt_ret.rolling(20).mean(), 60)
    regime_mask = np.sign(mkt_mom)

    # 6. Signal Synthesis: Balanced combination with liquidity filter applied at the end
    raw_signal = (0.3 * trend_consistency + 0.3 * gap_signal + 0.4 * lead_lag)
    
    # 7. Optimized Smoothing: 252-day DECAYLINEAR to improve rank autocorr and lower turnover
    liquidity_filter = 1.0 / (1.0 + amihud.rank(axis=1))
    smoothed_signal = DECAYLINEAR(raw_signal, 252) * regime_mask * liquidity_filter

    # Final Tail-Risk Management: Normalize by Parkinson volatility
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Rank final cross-sectional result
    return RANK(final_signal)