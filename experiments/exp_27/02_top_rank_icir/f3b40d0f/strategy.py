from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    cp = c.shift(1)
    op = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. New Mechanism: Overnight vs Intraday return gap
    # Captured to exploit distinct microstructure regimes
    overnight = (op / cp - 1)
    intraday = (c / op - 1)
    gap_signal = overnight - intraday

    # 2. Refined Liquidity-conditioned drift
    # Use residual drift filtered by volume-relative turnover ratio
    med_vol = vol.rolling(60).median()
    vol_ratio = vol / (med_vol + 1e-9)
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    drift = resid.rolling(20).sum() * vol_ratio

    # 3. Non-linear scaling via SIGNEDPOWER
    # Emphasize high-conviction signals in liquidity drift
    drift_scaled = SIGNEDPOWER(RANK(drift), 1.5)

    # 4. Composite signal combining gap and scaled drift
    # The additive combination targets diverse alpha sources
    raw_signal = RANK(gap_signal) + drift_scaled

    # 5. Temporal Smoothing: Apply 20-day DECAYLINEAR
    # Selected to balance responsiveness with turnover cost constraints
    smoothed = DECAYLINEAR(raw_signal, 20)

    # Final cross-sectional ranking enables beta-neutral projection
    # Ensures stability and Gaussian-like distribution for the book simulator
    return RANK(smoothed)