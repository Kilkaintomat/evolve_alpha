from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core features and transform to wide format for cross-sectional alignment
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP divergence normalized cross-sectionally
    # Using ZSCORE ensures the signal remains scale-invariant across the universe
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = ZSCORE(vwap_div)

    # 2. Volatility: Shorter-window Parkinson range for responsive regime-adjustments
    # Using a 20-day window to capture rapid changes in volatility, normalized within the cross-section
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = ZSCORE(DECAYLINEAR(park, 20))

    # 3. Residual Momentum: Shorter 60-day window to improve information recency
    # Captured idiosyncratic momentum is more responsive to recent shifts
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Liquidity Tuning: Continuous rank-based penalty instead of binary filter
    # Using a 60-day median Amihud to ensure signal quality in liquid regimes
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_penalty = RANK(-amihud)

    # 5. Integrated Alpha Construction
    # Combining components with shorter windows and scaling by dynamic volatility
    # The signal is dampened by the cross-sectional volatility proxy to reduce noise
    raw_signal = (momentum - 0.5 * vwap_signal) * liq_penalty
    final_signal = raw_signal / (np.abs(vol_proxy) + 1.0)

    # 6. Final normalization to cross-sectional ranks for stable long-only book management
    # RANK is used to maintain strict turnover control in the long-only book
    return RANK(final_signal)