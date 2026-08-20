from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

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

    # 1. Microstructure: Normalized overnight gap signal
    # Increased relative weight later to capture independent open-day alpha
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.98, 1.02)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Tightened clipping to [1, 5] to remove extreme range outliers
    log_range = np.log((high / (low + 1e-9)).clip(1, 5))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Microstructure: VWAP-to-Close deviation for relative pricing
    vwap_deviation = RANK((vwap - c) / (c + 1e-9))

    # 4. Liquidity Filter: Non-linear impact factor
    # Use negative exponential of Amihud to reward liquidity more aggressively
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    liquidity_filter = (-amihud).apply(np.exp)

    # 5. Structural Flow: Price-Volume Divergence correlation
    price_vol_corr = ret.rolling(60).corr(vol.pct_change(1))
    divergence_factor = RANK(-price_vol_corr)

    # 6. Adaptive Regime Filter: Market momentum volatility filter
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 7. Signal Synthesis: Increased weights on overnight gap and liquidity
    # Balanced to prioritize execution-friendly, microstructure-based signals
    raw_signal = (0.20 * trend_consistency + 
                  0.30 * overnight_gap + 
                  0.15 * divergence_factor + 
                  0.25 * liquidity_filter + 
                  0.10 * vwap_deviation)

    # 8. Smoothing: Longer EMA window to reduce signal churn and turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask

    # 9. Final Vol-scaling for risk parity using refined Parkinson range
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Return cross-sectional rank
    return RANK(final_signal)