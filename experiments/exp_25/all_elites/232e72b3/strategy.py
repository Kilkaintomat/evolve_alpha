from __future__ import annotations
import pandas as pd
from helper import RANK, SHIFT, TS_CORR, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract input data
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Mechanism 1: Long-term alpha from lead-lag relationship (parent logic)
    # Using a 60-day window instead of 200 for better responsiveness to current market regime
    alpha_corr = TS_CORR(SHIFT(o - c, 1), c, 60)

    # Mechanism 2: Microstructure alpha via VWAP distance
    # Measures price pressure relative to typical volume-weighted execution
    vwap_dist = c / (v + 1e-9) - 1

    # Combine signals and apply cross-sectional ZSCORE to standardize
    raw_signal = RANK(alpha_corr) + RANK(vwap_dist)

    # Mechanism 3: Beta-residualization
    # Ensure the alpha is idiosyncratic by removing market sensitivity
    beta = REGBETA(ret, mkt_ret, 250)
    signal_residual = raw_signal - (beta * mkt_ret.reindex(raw_signal.index, method='ffill'))

    # Mechanism 4: Turnover dampening (DECAYLINEAR)
    # Apply heavy exponential smoothing to ranking to reduce turnover regularizer penalty
    final_signal = DECAYLINEAR(signal_residual, 20)

    # Return the standardized cross-sectional ranking
    return ZSCORE(final_signal)