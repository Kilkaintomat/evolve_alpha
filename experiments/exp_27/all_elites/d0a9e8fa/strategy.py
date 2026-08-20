from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Overnight and Intraday decomposition
    # Capturing separate regimes to improve information efficiency
    overnight_gap = (o / c_prev) - 1
    intraday_drift = (c / o) - 1
    
    # 2. Idiosyncratic Residual Trend
    # Estimate beta-neutral drift using 60-bar OLS window
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    drift = resid.rolling(20).sum()
    
    # 3. Liquidity-drift with non-linear sensitivity
    # Applying SIGNEDPOWER to accentuate significant idiosyncratic moves
    med_vol = vol.rolling(60).median()
    vol_ratio = vol / (med_vol + 1e-9)
    liquidity_drift = SIGNEDPOWER(RANK(drift), 2.0) * RANK(vol_ratio)

    # 4. Volatility Scaling
    # Relative Parkinson range to identify exhaustion regimes
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_norm = parkinson.rolling(20).mean() / (parkinson.rolling(60).mean() + 1e-6)
    vol_adj = vol_norm.pow(0.5)

    # 5. Composite signal construction
    # Balanced interaction of overnight dynamics and idiosyncratic drift
    raw_signal = (RANK(overnight_gap) + RANK(intraday_drift) + liquidity_drift) / (vol_adj + 1e-6)

    # 6. Temporal smoothing: 40-day decay to reduce turnover
    # Increased window to align with lower decay horizon and reduce costs
    smoothed = DECAYLINEAR(raw_signal, 40)

    # Final cross-sectional ranking
    return RANK(smoothed)