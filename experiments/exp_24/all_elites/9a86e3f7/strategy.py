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
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Overnight gap signal, tightened clipping to reduce noise
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.98, 1.02)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Use tighter clipping (0.5, 5.0) to exclude extreme outliers in range calculation
    log_range = np.log((high / (low + 1e-9)).clip(0.5, 5.0))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Microstructure: VWAP-to-Close deviation for mean-reversion
    vwap_deviation = RANK((vwap - c) / (c + 1e-9))

    # 4. Liquidity Filter: Amihud factor for institutional friction
    amihud = (ret.abs() / (vol * c + 1e-6)).rolling(60).mean()
    liquidity_filter = RANK(-amihud)

    # 5. Structural Flow: Price-Volume Divergence correlation
    price_vol_corr = ret.rolling(60).corr(vol.pct_change(1))
    divergence_factor = RANK(-price_vol_corr)

    # 6. Regime Filter: Market volatility normalization
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 7. Signal Synthesis: Balanced combination with overnight gap importance boosted
    raw_signal = (0.2 * trend_consistency + 
                  0.3 * overnight_gap + 
                  0.15 * divergence_factor + 
                  0.2 * liquidity_filter + 
                  0.15 * vwap_deviation)

    # 8. Smoothing: Longer windows (120/240) to minimize signal churn and improve persistence
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 120) + 0.5 * DECAYLINEAR(raw_signal, 240)) * regime_mask

    # 9. Final Vol-scaling for risk parity using Parkinson volatility
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Return final cross-sectional rank
    return RANK(final_signal)