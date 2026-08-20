from __future__ import annotations
import pandas as pd
from helper import RANK, DELTA, TS_CORR, LOG, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices, volume, and market data for microstructure analysis
    o = panel["open"].unstack("secid")
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # Calculate intraday return: (c - o) / o
    raw_ret = (c - o) / (o + 1e-12)
    
    # Market neutralization: estimate beta and remove market component to isolate residual alpha
    # Using a 20-day window to remain sensitive to recent risk exposure shifts
    beta = REGBETA(raw_ret, mkt_ret, 20)
    res_ret = raw_ret - beta.shift(1) * mkt_ret
    
    # Volume rank: 2-day log volume change as a proxy for liquidity shocks
    a = RANK(DELTA(LOG(v + 1e-12), 2))
    # Return rank: residual intraday return to avoid market-driven volume correlations
    b = RANK(res_ret)
    
    # Raw correlation signal between volume shock and return
    # Expanded window to 10 days to capture more stable microstructure patterns
    raw_signal = -1.0 * TS_CORR(a, b, 10)
    
    # Apply DECAYLINEAR smoothing to reduce turnover and align with information persistence
    # 20-day decay is chosen to balance responsiveness with the turnover penalty limit
    return DECAYLINEAR(raw_signal, 20)