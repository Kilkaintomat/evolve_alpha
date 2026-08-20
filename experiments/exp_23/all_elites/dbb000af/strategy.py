from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and flow data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # Amihud liquidity measure (illiquidity proxy): abs_return / ruble_turnover
    # High values indicate lower liquidity/higher price impact for a given order
    amihud = (ret.abs() / (val + 1e-12)).replace([np.inf, -np.inf], np.nan)
    # Compute 20-day average illiquidity to normalize the signal
    avg_amihud = TS_MEAN(amihud, 20)

    # Microstructure inefficiency: Deviation from VWAP
    # We use (vw - c) since positive price slippage relative to VWAP often precedes reversion
    vwap_spread = (vw - c) / (c + 1e-12)

    # Combine spread with inverse illiquidity to filter out low-conviction/toxic flow
    # Stocks with high illiquidity have their spread signal dampened
    raw_signal = vwap_spread / (avg_amihud + 1e-12)

    # Apply DECAYLINEAR smoothing to reduce turnover churn (from prior 264.5)
    # Window set to 20 to balance signal reaction speed with the 0.0025 turnover penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # Cross-sectional ranking ensures distribution consistency for the long-only book
    # This stabilizes the input to the portfolio engine compared to raw spread values
    return RANK(smoothed_signal)