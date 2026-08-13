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
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Microstructure: VWAP-to-Close deviation to capture relative pricing inefficiencies
    vwap_deviation = RANK((vwap - c) / (c + 1e-9))

    # 4. Liquidity Filter: Amihud impact factor to prioritize execution quality
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    liquidity_filter = RANK(-amihud)

    # 5. Structural Flow: Price-Volume Divergence correlation
    price_vol_corr = ret.rolling(60).corr(vol.pct_change(1))
    divergence_factor = RANK(-price_vol_corr)

    # 6. Adaptive Regime Filter: Smoother transition than raw tanh
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 7. Signal Synthesis: Balanced combination with increased focus on liquidity and microstructure
    # Weights adjusted to favor execution-friendly and microstructure-based signals
    raw_signal = (0.25 * trend_consistency + 
                  0.15 * overnight_gap + 
                  0.20 * divergence_factor + 
                  0.25 * liquidity_filter + 
                  0.15 * vwap_deviation)

    # 8. Smoothing: Shortened windows (60/120) to balance turnover and responsiveness
    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 60) + 0.4 * DECAYLINEAR(raw_signal, 120)) * regime_mask

    # 9. Final Vol-scaling for risk parity
    std_adj = np.sqrt(log_range.rolling(60, min_periods=20).mean()) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Return cross-sectional rank for stable long-only book participation
    return RANK(final_signal)