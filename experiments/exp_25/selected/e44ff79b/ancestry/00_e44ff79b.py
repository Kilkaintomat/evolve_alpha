from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Calculate microstructure pressure: price deviation from VWAP
    # This captures short-term exhaustion/accumulation dynamics
    pressure = (close / vwap) - 1.0

    # Estimate trailing 250-bar beta for residualization
    # This removes market directional bias to satisfy the beta-neutral requirement
    beta = REGBETA(ret, mkt_ret, 250)
    
    # Adjust returns to be beta-neutral (residual returns)
    # We shift beta by 1 to prevent look-ahead bias in the residualization process
    residual_ret = ret - beta.shift(1) * mkt_ret

    # Composite signal: Combine pressure with residual returns to capture both 
    # momentum and liquidity-based microstructure exhaustion
    raw_signal = pressure * residual_ret

    # Stabilize factor via decay-linear smoothing to reduce excessive churn
    # This addresses the high turnover penalty (277.2) observed in prior candidates
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # Final cross-sectional ranking provides a stable, market-neutral alpha factor
    return RANK(smoothed_signal)