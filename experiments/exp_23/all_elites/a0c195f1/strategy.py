from __future__ import annotations
import pandas as pd
from helper import RANK, DELTA, TS_CORR, LOG, DECAYLINEAR, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data; unstack to (begin x secid)
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Capture microstructure friction via volume-price divergence
    # We use Delta(log(v)) and return to capture trend-volume behavior
    a = RANK(DELTA(LOG(v), 2))
    b = RANK((c - o) / o)
    
    # 2. Use a longer DECAYLINEAR horizon (120) to force signal persistence
    # This replaces the short 6-day window to reduce noise and turnover churn
    raw_signal = -1.0 * DECAYLINEAR(TS_CORR(a, b, 10), 120)

    # 3. Apply 60-day adaptive beta neutralization
    # Shorter window (60 vs 252) adapts to regime shifts better for B2 performance
    beta = REGBETA(ret, mkt, 60)
    neutralized = raw_signal - (beta * mkt.shift(1))

    # 4. Final rank-based EMA smoothing
    # This smoothens the signal across cross-sections to reduce day-to-day rank flips
    # and improve the RankICIR by prioritizing persistent structural alpha
    final_factor = RANK(EMA(neutralized, 20))

    return final_factor