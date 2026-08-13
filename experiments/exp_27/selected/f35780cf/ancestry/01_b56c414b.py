from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    cp = c.shift(1)
    op = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Overnight vs Intraday gap
    # Captures mean reversion tendencies across market sessions
    overnight = (op / cp - 1)
    intraday = (c / op - 1)
    gap_signal = overnight - intraday

    # 2. Risk Adjustment: Parkinson volatility ratio
    # Normalizes signal strength by identifying periods of abnormal volatility
    def get_parkinson(hi, lo, win):
        return (np.log(hi / (lo + 1e-9))**2 / (4 * np.log(2))).rolling(win).mean().pow(0.5)
        
    vol_short = get_parkinson(h, l, 5)
    vol_long = get_parkinson(h, l, 60)
    vol_norm = vol_short / (vol_long + 1e-6)

    # 3. Liquidity-conditioned drift
    # residual drift combined with volume-relative turnover ratio
    med_vol = vol.rolling(60).median()
    vol_ratio = vol / (med_vol + 1e-9)
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    drift = resid.rolling(20).sum() * vol_ratio

    # 4. Composite signal with volatility scaling
    # Interaction of drift conviction, gap signals, and vol-norm stabilizer
    raw_signal = (RANK(gap_signal) + SIGNEDPOWER(RANK(drift), 1.2)) / (1 + vol_norm)

    # 5. Temporal Smoothing: Apply 15-bar DECAYLINEAR
    # Responsive smoothing reduces turnover while allowing quicker alpha capture
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Return ZSCORE of RANK to stabilize the cross-sectional distribution
    # Essential for beta-neutral projection and book risk management
    return ZSCORE(RANK(smoothed))