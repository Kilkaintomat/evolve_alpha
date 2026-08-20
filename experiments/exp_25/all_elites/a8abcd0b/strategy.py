from __future__ import annotations
import numpy as np
import pandas as pd
from helper import REGBETA, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Microstructure anomaly: Close vs VWAP divergence
    # Price tends to mean-revert to the volume-weighted average price in the short term
    divergence = (vwap - close) / (close + 1e-9)

    # Beta-neutralization: remove market sensitivity
    # Calculate beta against market return on a 250-bar window
    beta = REGBETA(ret, mkt_ret, 250)
    # Orthogonalize the signal to market beta to ensure pure stock-specific alpha
    signal_residual = divergence - beta * mkt_ret

    # Apply EMA smoothing to reduce rank churn while maintaining responsiveness to recent shocks
    # Using a 5-day decay allows for faster adaptation than the previous 20-day window
    smoothed = EMA(signal_residual, 5)

    # Return ranked factor to ensure relative cross-sectional ordering
    return RANK(smoothed)