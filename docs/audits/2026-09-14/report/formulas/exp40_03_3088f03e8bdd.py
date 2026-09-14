from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, REGBETA, EMA, RANK, DELTA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for alpha calculation
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Market-Neutral Residual Momentum
    # Use 80-bar window for stable beta estimation, reducing idiosyncratic noise
    beta = REGBETA(ret, mkt, 80)
    resid_ret = ret - SHIFT(beta, 1) * mkt
    
    # Apply non-linear transform via SIGNEDPOWER to capture momentum mean-reversion at extremes,
    # followed by EMA smoothing to stabilize the momentum signal
    mom = EMA(SIGNEDPOWER(resid_ret, 0.5), 20)
    
    # 2. Dynamic Short-term Reversal
    # Increase weight to -0.4 to capture stronger hourly mean-reversion signals
    rev = -0.4 * DELTA(ret, 1)
    
    # 3. ZSCORE components for consistent cross-sectional contribution
    # Normalizing before summation prevents one component from dominating due to scale discrepancies
    mom_z = ZSCORE(mom)
    rev_z = ZSCORE(rev)
    combined_signal = mom_z + rev_z

    # 4. Liquidity-Adjusted Volatility Scaling
    # Retain RANK-based scaling which effectively dampens signals in low-liquidity/high-volatility regimes
    vol_scale = RANK(h - l) / (RANK(v) + 1e-9)

    # 5. Smoothing
    # Reduce EMA span from 30 to 15 to increase signal responsiveness and improve IC
    raw = combined_signal * vol_scale
    factor = EMA(raw, 15)

    # 6. Final cross-sectional normalization
    return ZSCORE(factor)