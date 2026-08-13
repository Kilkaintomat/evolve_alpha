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

    # 1. Microstructure: Normalized overnight gap signal (Increased weight target)
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.98, 1.02)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Narrowed clipping to (1, 3) to exclude noise-driven outliers
    log_range = np.log((high / (low + 1e-9)).clip(1, 3))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity Filter: Non-linear Amihud impact factor
    # Using negative power transformation to favor top liquid names
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    liquidity_filter = (1.0 / (amihud.rank(axis=1) + 1.0))**0.5

    # 4. Structural Flow: Price-Volume Divergence
    price_vol_corr = ret.rolling(60).corr(vol.pct_change(1))
    divergence_factor = RANK(-price_vol_corr)

    # 5. Adaptive Regime Filter: Smoothed momentum
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 6. Signal Synthesis: Balanced with higher overnight weight & non-linear liquidity
    raw_signal = (0.20 * trend_consistency + 
                  0.30 * overnight_gap + 
                  0.20 * divergence_factor + 
                  0.30 * RANK(liquidity_filter))

    # 7. Smoothing: Longer horizons to reduce turnover
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 60) + 0.5 * DECAYLINEAR(raw_signal, 252)) * regime_mask

    # 8. Final Vol-scaling for risk parity
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    return RANK(final_signal)