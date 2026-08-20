from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data for microstructure calculation
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # VWAP divergence captures institutional execution pressure
    raw_signal = (vw / c) - 1.0
    
    # Parkinson range calculation to normalize signal by intraday volatility
    # This prevents high-volatility days from creating spurious factor extremes
    parkinson_vol = (h / l).apply(lambda x: x.rolling(60).apply(lambda y: (y.apply(lambda z: (z**2) / (4 * 2.35)).sum())**0.5))
    
    # Volume abnormality detector to focus signal on high-conviction liquidity events
    # Interaction term helps ensure the divergence is backed by significant trading activity
    vol_norm = vol / TS_MEAN(vol, 60)
    
    # Combine microstructure divergence with volatility normalization and volume feedback
    combined_signal = (raw_signal / (parkinson_vol + 1e-9)) * vol_norm
    
    # Apply DECAYLINEAR (60 bars) to enforce lower signal churn and improve persistence
    # This enforces structural alpha over reactive, noise-heavy intraday trading
    return DECAYLINEAR(combined_signal, 60)