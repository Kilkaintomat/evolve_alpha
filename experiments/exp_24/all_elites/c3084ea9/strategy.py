from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap (window 120)
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.98, 1.02)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency (window 120)
    log_range = np.log((high / (low + 1e-9)).clip(1, 5))**2
    parkinson = log_range.rolling(120).mean()
    trend_consistency = RANK(RSQUARE_T(c, 120) / (parkinson + 1e-9))

    # 3. Intraday Reversal: VWAP vs Close (window 120)
    vwap_deviation = RANK((vwap - c) / (c + 1e-9))

    # 4. Liquidity Filter: Non-linear impact factor (window 120)
    amihud = (ret.abs() / (val + 1e-6)).rolling(120).mean()
    liquidity_filter = (-amihud).apply(np.exp)

    # 5. Macro-Regime Mask: Market momentum + FX volatility interaction
    mkt_vol = TS_STD(mkt_ret, 120) + 1e-9
    fx_vol = TS_STD(usdrub.pct_change(), 120) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(120).mean() / (mkt_vol + fx_vol))

    # 6. Signal Synthesis: Combined microstructure and trend indicators
    raw_signal = (0.25 * trend_consistency + 
                  0.30 * overnight_gap + 
                  0.25 * liquidity_filter + 
                  0.20 * vwap_deviation)

    # 7. Adaptive Smoothing: Consistent 120-bar decay to minimize churn
    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask

    # 8. Volatility-adjusted return scaling for stable cross-sectional ranking
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Final cross-sectional rank for stable long-only book participation
    return RANK(final_signal)