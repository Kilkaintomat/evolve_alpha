from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Microstructure: VWAP divergence with volume condition
    # Institutional conviction factor: divergence weighted by normalized volume
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    rel_vol = volume / volume.rolling(252).median()
    micro_signal = vwap_divergence * rel_vol

    # 2. Residual Momentum: Idiosyncratic component only
    # Using 250-bar decay window (increased from 120) to reduce signal churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum_signal = DECAYLINEAR(resid_ret, 250)

    # 3. Macro Tilt: Brent oil trend
    # Captures macro-sensitivity as a conditioning tilt for the momentum component
    brent_trend = (brent / brent.shift(60)) - 1.0
    macro_tilt = RANK(brent_trend)

    # 4. Integrated Signal Composition
    # Separating momentum and microstructure to give them distinct cross-sectional roles
    # Applying macro-tilt to dampen signals poorly aligned with commodity trends
    raw_signal = (momentum_signal * (1.0 + macro_tilt)) - (0.5 * micro_signal)

    # 5. Normalization
    # Enforcing strict cross-sectional ordering via RANK(ZSCORE) to bound outlier influence
    return RANK(ZSCORE(raw_signal))