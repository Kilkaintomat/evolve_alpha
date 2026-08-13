from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Capture overnight gap: (Open_t / Close_{t-1}) - 1
    # This captures overnight sentiment vs intraday performance
    gap = (open_p / close.shift(1)) - 1
    
    # 2. Corwin-Schultz spread proxy: (High/Low) - 1
    # Measures liquidity friction which is often mean-reverting
    spread = (high / low) - 1
    
    # 3. Combine signals with decaying memory to favour recent trends
    # Use decay to smooth churn while reacting to recent friction
    raw_signal = DECAYLINEAR(gap - spread, 10)
    
    # 4. Normalize by cross-sectional volatility for consistency
    # TS_STD of the signal provides a risk-adjusted weight for the cross-section
    vol_norm = TS_STD(raw_signal, 20)
    factor = raw_signal / (vol_norm + 1e-9)
    
    # 5. Return cross-sectional ZSCORE to ensure stable long-only book
    return ZSCORE(factor)