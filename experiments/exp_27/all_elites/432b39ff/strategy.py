from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz liquidity/volatility proxy (high/low ratio)
    # Captures intraday market structure and liquidity frictions more reliably than price-vwap gaps.
    hl_ratio = (high / low) - 1
    
    # 2. Volatility-scaled overnight gap return
    # Penalize erratic price jumps by scaling the gap with local volatility.
    gap = (open_price / close.shift(1)) - 1
    vol_adj = TS_STD(gap, 20) + 1e-9
    adj_gap = gap / vol_adj
    
    # 3. Liquidity-weighted interaction
    # Use mean volume rank as a baseline to ensure we prioritize liquid names.
    vol_norm = RANK(TS_MEAN(volume, 20))
    
    # 4. Synthesize alpha
    # Combining microstructure proxy with volatility-scaled price return
    raw_signal = (hl_ratio + adj_gap) * vol_norm
    
    # 5. Temporal smoothing (60-bar)
    # Extended decay window to reduce turnover and align with T+1 execution constraints.
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 6. Final ranking for beta-neutrality
    # ZSCORE for stable book projection across the whole cross-section.
    return ZSCORE(RANK(smoothed))