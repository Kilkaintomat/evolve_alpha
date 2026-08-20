from __future__ import annotations
import pandas as pd
from helper import RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core pricing and liquidity metrics as wide-format dataframes
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Price-Volume Divergence: Identify price exhaustion relative to VWAP
    # This captures the deviation from the average execution price.
    price_pressure = (c / v) - 1.0
    
    # 2. Volume-Conditioned Liquidity Weight: Scale pressure by relative volume
    # Higher volume signals higher conviction in the price deviation.
    vol_ma = vol.rolling(20).mean()
    vol_conviction = vol / (vol_ma + 1e-9)
    
    # 3. Microstructure noise normalization using Parkinson range
    # Dividing by realized volatility ensures consistent magnitude across regimes.
    parkinson = (h / l).rolling(20).apply(lambda x: (x**2).mean()**0.5)
    
    # 4. Integrate signals: Combine pressure, conviction, and volatility normalization
    # We prioritize high-volume deviations while dampening noise-driven outliers.
    raw_signal = (price_pressure * vol_conviction) / (parkinson + 1e-9)
    
    # 5. Fast-response smoothing to capture microstructure reversals
    # Reducing the EMA window to 8 days to improve reactivity vs the 20-day baseline.
    smoothed_signal = EMA(raw_signal, 8)
    
    # 6. Cross-sectional rank transformation for selection stability
    # Provides stable, bounded weights for the long-only strategy.
    return RANK(smoothed_signal)