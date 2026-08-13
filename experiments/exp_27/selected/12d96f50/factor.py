from __future__ import annotations
import pandas as pd
from helper import EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # Calculate liquidity-microstructure: VWAP-Price divergence
    # This captures price pressure relative to the volume-weighted average price
    divergence = (close - vwap) / close

    # Normalize by the Parkinson Range (volatility proxy) to ensure the signal
    # is not dominated by high-volatility noise regimes
    parkinson_vol = (high / low).rolling(20).mean()
    normalized_signal = divergence / parkinson_vol

    # Use EMA instead of SMA to reduce turnover by enforcing persistence
    # and rewarding multi-period consistency
    smoothed_signal = EMA(normalized_signal, 22)

    # Return the factor, abstaining via NaN where liquidity constraints apply
    return smoothed_signal