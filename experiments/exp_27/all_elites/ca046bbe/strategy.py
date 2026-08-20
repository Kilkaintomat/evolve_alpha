from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    op = panel['open'].unstack('secid')
    cp = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Overnight vs Intraday gap
    # Captures mean reversion tendencies across market sessions
    overnight = (op / cp - 1)
    intraday = (c / op - 1)
    # Rank-based decomposition to keep signal distribution stable
    gap_signal = RANK(overnight) - RANK(intraday)

    # 2. Liquidity-Beta Interaction
    # Measures correlation between stock volume and market-wide liquidity shocks
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    # Use volume relative to its 60-bar median to proxy institutional flow pressure
    med_vol = val.rolling(60).median()
    vol_pressure = val / (med_vol + 1e-9)
    # Alpha is the interaction of residual drift and volume pressure
    drift_conviction = resid.rolling(20).mean() * vol_pressure

    # 3. Composite Alpha Mechanism: Multiplicative combination
    # Use non-linear interaction to filter for high-conviction events only
    # Multiplicative structure preserves the alignment of gap and drift
    raw_signal = gap_signal * RANK(drift_conviction)

    # 4. Temporal Smoothing: 15-bar DECAYLINEAR
    # Responsive smoothing reduces turnover while allowing quicker alpha capture
    # Replaces slower 40-bar EMA to improve information decay horizon
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Return ZSCORE of RANK to stabilize the cross-sectional distribution
    # Essential for beta-neutral projection and book risk management
    return ZSCORE(RANK(smoothed))