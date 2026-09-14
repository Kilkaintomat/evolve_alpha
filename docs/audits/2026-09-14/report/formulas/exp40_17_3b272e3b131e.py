from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, RANK, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    mkt = panel["mkt_ret"].unstack("secid")

    # Calculate price midpoint for directional movement
    # Using a 10-bar window captures standard intraday momentum
    mid = (h + l) / 2
    mid_diff = mid - SHIFT(mid, 10)

    # Normalize range and volume to mitigate outlier impact on the cross-section
    # Using EMA(v) to stabilize the volume proxy before ranking
    range_norm = RANK(h - l)
    vol_norm = RANK(EMA(v, 10))
    
    # Combine momentum with liquidity-adjusted range
    # Removing the reversal component to reduce signal conflict and noise
    raw = mid_diff * (range_norm / (vol_norm + 1e-9))

    # Beta-neutralization using a larger 120-bar window for better stability
    # This ensures the factor is truly idiosyncratic and not just a market beta play
    beta = REGBETA(raw, mkt, 120)
    resid = raw - beta * mkt

    # Smooth the factor with a longer EMA(60) window to reduce turnover
    # This reduces signal churn and lowers the turnover regularization penalty
    factor = EMA(resid, 60)

    # Final cross-sectional normalization to stabilize distribution
    return ZSCORE(factor)