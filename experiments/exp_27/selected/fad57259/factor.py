from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
    # Captures liquidity and intraday volatility; more robust than raw volume ranks
    hl_ratio = (high / low) - 1
    volatility_proxy = EMA(hl_ratio, 20)
    
    # 2. VWAP pressure: Intraday liquidity imbalance scaled by volatility
    # Uses 20-bar rolling standard deviation to suppress noisy regimes
    vol_adj = TS_STD(close, 20) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_adj
    
    # 3. Structural inefficiency: Overnight gap measurement
    # Compares open price to previous close to capture overnight sentiment decay
    gap = (open_price / close.shift(1)) - 1
    
    # 4. Synthesize alpha: Combine liquidity proxy, microstructure, and price gaps
    # The combination creates an orthogonal alpha compared to pure momentum
    raw_signal = (vwap_pressure + gap) / (volatility_proxy + 1e-9)
    
    # 5. Temporal smoothing: EMA(60) reduces churn and aligns with T+1 execution
    # 60-bar window is chosen to prioritize persistence over short-term noise
    smoothed = EMA(raw_signal, 60)
    
    # 6. Final ranking: ZSCORE ensures stable projection for beta-neutral book
    # Returning rank to satisfy cross-sectional ordering requirements
    return ZSCORE(RANK(smoothed))