from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure signal: VWAP pressure
    # Captures intraday liquidity imbalance between current price and volume-weighted average
    vwap_pressure = (close / vwap) - 1
    
    # 2. Structural inefficiency: Overnight gap mean reversion
    # Captured as the return from yesterday close to today open, normalized to capture overnight sentiment
    gap = (open_price / close.shift(1)) - 1
    
    # 3. Liquidity conditioning: Abnormal Volume
    # Normalizing volume by a 60-bar mean to highlight high-conviction institutional trades
    vol_norm = volume / (TS_MEAN(volume, 60) + 1e-9)
    
    # 4. Synthesize alpha
    # Combine microstructure and gap, weighted by volume activity to focus on high-conviction names
    raw_signal = (vwap_pressure + gap) * vol_norm
    
    # 5. Temporal smoothing: DECAYLINEAR
    # Using a 60-bar linear decay to improve information retention and reduce turnover costs
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 6. Cross-sectional cross-section normalization
    # Final ranking for beta-neutrality and ZSCORED for book projection stability
    return ZSCORE(RANK(smoothed))