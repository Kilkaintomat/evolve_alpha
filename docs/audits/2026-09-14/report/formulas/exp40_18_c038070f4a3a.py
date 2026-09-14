from __future__ import annotations
import pandas as pd
from helper import SHIFT, RANK, ZSCORE, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation
    # Using adj_close for returns and high/low/volume for liquidity/momentum
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt = panel["mkt_ret"].unstack("secid")

    # 1. Momentum Component: 10-bar midpoint difference captures trend velocity
    mid = (h + l) / 2
    mid_diff = mid - SHIFT(mid, 10)

    # 2. Liquidity Adjustment: Normalize cross-sectional volatility relative to volume
    # This stabilizes the momentum signal across different liquidity regimes
    vol_score = RANK(h - l) / (RANK(v) + 1e-9)
    
    # 3. Combine momentum with stronger mean-reversion signal
    # Increasing weight of RANK(ret) to -1.5 as per insight to capture short-term alpha
    # Multiplied by vol_score to scale signal by liquidity
    raw = (mid_diff - 1.5 * RANK(ret)) * vol_score

    # 4. Beta Neutralization: Ensure factor is idiosyncratic to the market
    # 60-bar window provides stable beta estimation for hourly data
    beta = REGBETA(raw, mkt, 60)
    resid = raw - SHIFT(beta, 1) * mkt

    # 5. Smoothing: Apply EMA with a 50-bar span to force persistence and reduce turnover
    # This addresses high churn and low autocorrelation issues identified in lineage
    factor = EMA(resid, 50)

    # 6. Normalize cross-sectionally to ensure stability
    return ZSCORE(factor)