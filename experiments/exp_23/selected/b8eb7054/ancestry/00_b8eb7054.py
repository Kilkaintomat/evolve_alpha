from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, DECAYLINEAR, REGBETA, TS_CORR, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract data components for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: VWAP divergence captures liquidity-driven pressure
    vwap_bias = (c - vwap) / (vwap + 1e-12)

    # 2. Volume-conditioned price pressure: use 20-day correlation to capture idiosyncratic signal
    vol_reversal = TS_CORR(ret, v, 20)
    
    # 3. Combine components with scaling to ensure consistent cross-sectional contribution
    raw_signal = SCALE(RANK(vwap_bias)) + SCALE(RANK(vol_reversal))

    # 4. Smoothing: Increased DECAYLINEAR window to 120 for lower churn and higher stability
    smoothed_signal = DECAYLINEAR(raw_signal, 120)

    # 5. Beta-neutralization: Remove market beta to focus on idiosyncratic residual alpha
    beta = REGBETA(ret, mkt, 252)
    neutralized = smoothed_signal - (beta.shift(1) * mkt)

    # 6. Parkinson volatility scaling: Using 60-day window for robust regime adjustment
    # Captured via H/L log range to better reflect microstructure noise
    parkinson = (h / (l + 1e-8)).apply(lambda x: 0.361 * (x**2)).rolling(60).mean()
    vol_scale = (parkinson + 1e-9)**0.5
    
    # 7. Add trend-persistence penalty to improve Martin recency; favor stocks near highs
    trend_filter = c / (TS_MAX(c, 252) + 1e-9)
    final_signal = (neutralized / vol_scale) * trend_filter

    # 8. Final cross-sectional ranking provides a standard signal for the long-only book
    return RANK(final_signal)