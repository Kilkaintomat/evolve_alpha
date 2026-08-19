from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking the necessary fields for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # Calculate VWAP deviation: (close - vwap) / close
    # This captures the microstructure inefficiency between closing price and daily volume-weighted average
    vwap_dev = (close - vwap) / (close + 1e-9)

    # Parkinson Range Volatility: (log(high/low))^2
    # Used to normalize the VWAP deviation, penalizing or rewarding based on volatility regime
    parkinson_vol = LOG(high / (low + 1e-9)) ** 2

    # Combine: Bet against price deviation when volatility is high (mean reversion potential)
    # Normalizing by volatility dampens signals in noisy, unreliable periods
    raw_signal = -1.0 * vwap_dev / (parkinson_vol + 1e-9)

    # Apply heavy smoothing (60 bars) to ensure signal persistence
    # This directly addresses the turnover_reg penalty by reducing daily churn
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Return ZSCORE to produce a normalized cross-sectional rank
    return ZSCORE(smoothed_signal)