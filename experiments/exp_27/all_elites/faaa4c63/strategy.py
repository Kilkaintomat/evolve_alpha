from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Volatility-adjusted VWAP pressure
    # Captures intraday liquidity imbalance, scaled by local volatility to suppress noise
    vol_adj = TS_STD(close, 20) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_adj
    
    # 2. Structural inefficiency: Overnight gap
    gap = (open_price / close.shift(1)) - 1
    
    # 3. Robust liquidity conditioning
    # Using rank to ensure consistency across different liquidity regimes
    vol_norm = RANK(volume)
    
    # 4. Synthesize alpha
    # Combine microstructure and gap, weighted by volume rank to prioritize active names
    raw_signal = (vwap_pressure + gap) * vol_norm
    
    # 5. Temporal smoothing
    # Using a 20-bar linear decay to improve responsiveness and reduce turnover
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # 6. Final ranking for beta-neutrality
    # ZSCORE for stable book projection stability across the whole cross-section
    return ZSCORE(RANK(smoothed))