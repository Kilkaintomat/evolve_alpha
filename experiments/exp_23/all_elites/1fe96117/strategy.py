from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking base data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: VWAP divergence as a normalized institutional pressure proxy
    # Using ZSCORE of divergence to neutralize cross-sectional scales
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = ZSCORE(vwap_div)

    # 2. Residual Momentum: Long-term structural component (252 bars)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 3. Regime Filter: Long-term BRENT slope for macro-trend modulation
    # 252-bar trend is more stable than daily volatility regimes
    brent_slope = (brent / brent.shift(252)) - 1.0
    regime_adj = 1.0 + brent_slope.rolling(20).mean()

    # 4. Trend Consistency: Ensure momentum signal is high-conviction
    # Only trade if momentum matches its own 60-day sign trend
    trend_cons = np.sign(momentum) * np.sign(momentum.rolling(60).mean())

    # 5. Signal Fusion: Combined momentum, divergence, and macro trend
    # Combining to capture structural trends moderated by microstructure
    raw_signal = (momentum * trend_cons - 0.2 * vwap_signal) * regime_adj

    # 6. Liquidity Mask: Threshold-based filter to abstain from illiquid names
    # Using median Amihud to exclude the bottom 40% of the cross-section
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
    liq_rank = RANK(amihud)
    liq_mask = (liq_rank < 0.6).astype(float)
    
    # 7. Final Stabilization: EMA smoothing to dampen remaining signal turnover
    final_signal = EMA(raw_signal * liq_mask, 5)

    # 8. Cross-sectional normalization for book consistency
    return ZSCORE(final_signal)