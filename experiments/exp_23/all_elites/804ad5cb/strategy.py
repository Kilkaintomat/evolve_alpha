from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core pricing and volume data to wide format to calculate cross-sectional interaction signals.
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Calculate microstructure pressure: distance of close from VWAP.
    # Stocks significantly deviating from their volume-weighted average often exhibit mean-reversion.
    # We add 1e-9 to prevent division by zero.
    vwap_pressure = (c - vwap) / (vwap + 1e-9)

    # Use turnover (shares / float) as a liquidity weight to filter for genuine volume-backed price moves.
    # This suppresses noise-driven price spikes and focuses on liquid anomalies.
    # We use a trailing 20-day mean of turnover to ensure the weight is stable.
    liq_weight = TS_MEAN(turnover, 20)

    # Combine the microstructure signal with the liquidity weight.
    raw_signal = vwap_pressure * liq_weight

    # Apply DECAYLINEAR smoothing to ensure signal persistence and reduce daily churn.
    # This reduces turnover costs and helps the factor survive the T+1 execution lag better than raw daily signals.
    return DECAYLINEAR(raw_signal, 10)