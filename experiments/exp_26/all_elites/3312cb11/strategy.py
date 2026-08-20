from __future__ import annotations
import pandas as pd
from helper import EMA, TS_SUM, ZSCORE, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for microstructure and macro analysis
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Price-VWAP divergence captures intraday conviction
    price_pressure = (close / (vwap + 1e-9)) - 1

    # 2. Amihud-like Liquidity Ratio: Price impact per unit of volume
    # Measures how 'expensive' it is to move price, normalized to volume
    amihud = abs(ret) / (vol / TS_MEAN(vol, 20) + 1e-9)

    # 3. Macro-Conditioning: Trend in FX to modulate systemic sensitivity
    # USDRUB is a primary driver for MOEX; we scale alpha by its recent momentum
    fx_momentum = (usdrub / SHIFT(usdrub, 60)) - 1

    # 4. Composite Alpha with non-linear dividend interaction
    # We bias the signal towards high-yield names to differentiate from pure growth/momentum
    raw_signal = price_pressure * (1.0 / (amihud + 1e-9)) * fx_momentum * (1.0 + div_yield)

    # 5. Smoothing and cross-sectional normalization
    # EMA with 10-bar window provides faster adaptation than 20-bar defaults
    smoothed = EMA(raw_signal, 10)
    
    # ZSCORE forces the output into a stable cross-sectional rankable space
    return ZSCORE(smoothed)