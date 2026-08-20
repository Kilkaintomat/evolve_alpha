from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core features for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP divergence normalized cross-sectionally
    # Using ZSCORE of the divergence handles price scale differences
    vwap_divergence = ZSCORE((close / (vwap + 1e-6)) - 1.0)

    # 2. Volatility term structure using Parkinson range
    # Captured as a ratio to identify regime shifts
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = DECAYLINEAR(park, 20)
    vol_long = DECAYLINEAR(park, 120)
    vol_ts = vol_short / (vol_long + 1e-6)
    
    # Constrain vol_ts to prevent extreme ranking flips
    vol_ts = vol_ts.clip(0.1, 10.0)

    # 3. Overnight Gap: Capture structural informaton leakage
    gap = (open_p / close.shift(1)) - 1.0

    # 4. Residual Momentum: Idiosyncratic component
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 5. Integrated Alpha Construction with multiplicative gap interaction
    # Combined signals dampened by volatility term structure
    raw_signal = (momentum + 0.5 * gap - 0.2 * vwap_divergence) / (vol_ts + 1e-6)

    # 6. Improved Liquidity filter: 20-bar median Amihud to capture shocks
    amihud = (ret.abs() / (val + 1e-10)).rolling(20).median()
    final_signal = raw_signal * RANK(-amihud)

    # 7. Final cross-sectional normalization for stability
    return ZSCORE(final_signal)