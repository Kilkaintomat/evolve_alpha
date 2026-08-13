from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Microstructure component: VWAP-relative drift
    # Measures cost of liquidity; rank normalized to prevent outlier sensitivity
    drift = RANK(c / (vw + 1e-12) - 1)

    # 2. Volume-Price interplay component
    # Captures flow persistence using 20-day rank correlation between returns and volume
    pv_flow = TS_CORR(RANK(ret), RANK(v), 20)

    # 3. Combined signal with decay-based smoothing
    # Multiplicative interaction prioritizes stocks where drift and flow align
    combined = drift * pv_flow
    smoothed = DECAYLINEAR(combined, 20)

    # 4. Beta-residualization and rank-based neutralization
    # Removing beta exposure to focus on idiosyncratic alpha
    beta = REGBETA(ret, mkt, 250)
    resid_alpha = smoothed - (beta.shift(1) * mkt)

    # 5. Final output: Rank to ensure consistent book sizing
    # Ensures that only the top 50 are prioritized for the long-only book
    return RANK(resid_alpha)