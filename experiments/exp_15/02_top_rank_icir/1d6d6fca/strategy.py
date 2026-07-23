from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and microstructure data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure pressure: (Close-VWAP)/VWAP
    # We use a power transformation of 0.8 instead of 0.5 to keep more signal variance
    div = (c - vw) / (vw + 1e-12)
    divergence = div.abs().pow(0.8) * (div > 0).astype(float).replace(0, -1)

    # 2. Volume conviction: emphasize moves occurring with higher-than-average volume
    # 20-day EMA volume provides a baseline for relative volume calculation
    rel_vol = vol / EMA(vol, 20)
    signal = divergence * rel_vol

    # 3. Reactive macro-trend conditioning
    # Shorter windows (20/5) capture immediate regime flips in FX, avoiding the lag of 120/60
    macro_trend = usdrub.rolling(20).mean().diff(5).apply(lambda x: (x > 0).astype(float) * 2 - 1)

    # 4. Smoothing and cross-sectional rank
    # 60-day EMA balances turnover reduction with signal persistence
    smoothed = EMA(signal * macro_trend, 60)
    
    # Return the ranked wide factor
    return RANK(smoothed)