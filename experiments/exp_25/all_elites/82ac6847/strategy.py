from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data for microstructure analytics
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Price exhaustion relative to VWAP: signals short-term buying/selling extremity
    # Deviation from vwap is a classic indicator of transient liquidity imbalances.
    pressure = (c / v) - 1.0
    
    # 2. Volume-based liquidity conditioning: scale by volume relative to 20-day mean
    # This ensures signal confidence increases with trading activity.
    vol_ma = vol.rolling(20).mean()
    liq_factor = vol / (vol_ma + 1e-9)
    
    # 3. Microstructure noise normalization: Parkinson range to damp regime volatility
    # Garman-Klass would be better, but Parkinson provides a robust range-based volatility proxy.
    parkinson = (h / l).rolling(20).apply(lambda x: (x**2).mean()**0.5)
    
    # 4. Combine signals: Pressure scaled by liquidity and dampened by volatility
    # We target mean reversion, so the signal is directional toward the VWAP anchor.
    raw_signal = (pressure * liq_factor) / (parkinson + 1e-9)
    
    # 5. Temporal smoothing: DECAYLINEAR 10-bar window for faster responsiveness than 20-day EMA
    # This reduces turnover penalty while keeping the alpha core fresh enough for T+1 execution.
    smoothed_signal = DECAYLINEAR(raw_signal, 10)
    
    # 6. Cross-sectional ranking for the long-only book constraint
    # Using rank ensures market neutrality in selection and limits individual asset influence.
    return RANK(smoothed_signal)