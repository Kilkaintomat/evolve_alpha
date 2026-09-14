from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, REGBETA, RANK, EMA, DELTA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Use 40-bar EMA to improve signal stability beyond the previous 30-bar setting
    c_s = EMA(c, 40)

    # Short-term momentum component (5-bar window) remains for immediate alpha capture
    mom_short = RANK(DELTA(c, 5))

    # Mean reversion using 40-bar window for better regime-relative price exhaustion signal
    mean_rev = (c_s - TS_MEAN(c_s, 40)) / (TS_STD(c_s, 40) + 1e-12)

    # Stochastic oscillator with 90-bar window to identify persistent trends
    stoch = (c_s - TS_MIN(l, 90)) / (TS_MAX(h, 90) - TS_MIN(l, 90) + 1e-12)

    # Volume normalization to filter liquidity noise
    v_norm = v / (TS_MEAN(v, 60) + 1e-12)
    
    # Non-linear combination using SIGNEDPOWER to amplify conviction without suppressing signals like multiplicative interaction
    # We combine momentum, mean reversion, trend, and volume signals additively and scale
    raw_combined = SIGNEDPOWER(RANK(mom_short) + RANK(mean_rev) + RANK(stoch) + RANK(v_norm), 1.2)

    # Beta neutralization using 30-bar window to reduce directional market risk
    beta = REGBETA(raw_combined, mkt, 30)
    resid = raw_combined - (beta.shift(1) * mkt)

    # Final cross-sectional rank for stable, normalized portfolio positioning
    return RANK(resid)