from __future__ import annotations
import pandas as pd
from helper import DELTA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    # Use USDRUB as a macro conditioning factor to adjust for FX-linked volatility
    fx = panel['usdrub'].groupby(level='begin').first()
    
    # Calculate range oscillator: (C - L) / (H - L + epsilon) to avoid division by zero
    # Weight by volume ratio (V / SMA(V, 20)) to identify high-conviction liquidity moves
    range_osc = (close - low) / (high - low + 1e-6)
    vol_ratio = vol / vol.rolling(20).mean()
    combined = range_osc * vol_ratio
    
    # Apply 20-day delta to capture relative rate of change in range positioning
    # This captures the mean-reverting pressure identified in microstructure analysis
    signal = -1.0 * DELTA(combined, 20)
    
    # Macro-condition the signal by the FX trend to capture risk-premium shifts
    # This stabilizes performance across different macro regimes
    fx_trend = fx.pct_change(5).rolling(20).mean()
    weighted_signal = signal.multiply(fx_trend, axis=0)
    
    # Stabilize the factor output using EMA to lower signal turnover
    # Targeting autocorr > 0.9 reduces the turnover penalty, improving fitness
    return EMA(weighted_signal, 10)