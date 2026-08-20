from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Idiosyncratic residual return isolation (120-day window to stabilize beta)
    beta = REGBETA(ret, mkt, 120)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Institutional VWAP pressure with non-linear scaling
    vwap_divergence = (c / (vw + 1e-8)) - 1.0
    vwap_pressure = SIGNEDPOWER(vwap_divergence, 2)

    # 3. Robust Liquidity: Corwin-Schultz spread estimator (daily high/low ratios)
    # Captures microstructure frictions without dependency on volume outliers
    log_hl = np.log(h / l + 1e-10)
    cs_spread = (log_hl**2) / (4 * np.log(2))
    liquidity_cost = cs_spread.rolling(20).median()
    
    # 4. Overnight Gap: Normalized event detection
    gap = (o / c.shift(1)) - 1.0
    gap_norm = gap / (gap.rolling(20).std() + 1e-8)

    # 5. Composite signal: Microstructure anomaly detection
    # Combine directional pressure, liquidity costs, and abnormal gaps
    raw_signal = (vwap_pressure * 0.4) - (RANK(liquidity_cost) * 0.3) + (gap_norm * 0.3)

    # 6. Macro-Regime Filter: Brent oil momentum as a structural multiplier
    # Normalize Brent move to determine regime strength
    brent_trend = (brent - brent.shift(20)) / (brent.rolling(60).std() + 1e-8)
    regime_filter = np.tanh(brent_trend)

    # 7. Smoothing: Moderate EMA to balance turnover and signal decay
    smoothed = EMA(raw_signal * regime_filter, 30)

    # 8. Final Output: RANK-based normalization for ordinal consistency
    return RANK(smoothed)