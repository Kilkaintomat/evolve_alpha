from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, EMA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Structural Momentum: IMAX (days since 30-day high) provides a persistent trend signal
    trend = IMAX(h, 30) / 30.0
    
    # 2. Microstructure: Amihud-style liquidity pressure (Value/Volume)
    # Normalizing by volume-weighted turnover to proxy market impact
    amihud = val / (vol + 1e-9)
    
    # 3. Regime Filter: Brent oil trend as a macro-contextual mask
    # Only prioritize signals when macro-regime is consistent (positive EMA slope)
    brent_trend = EMA(brent.pct_change(), 10)
    regime_mask = (brent_trend > 0).astype(float)

    # 4. Tail Risk Normalization: Parkinson Range Volatility
    # Captures intraday range-based volatility; more sensitive to tail risk than StdDev
    parkinson = (np.log(h / (l + 1e-9)) ** 2)
    risk_scaler = 1.0 / (EMA(parkinson, 20) + 1e-9)

    # 5. Composite Alpha Construction
    # Interacting momentum with liquidity and macro regime to prune noise
    raw_signal = (RANK(trend) - RANK(amihud)) * regime_mask
    
    # Final signal adjusted by risk and smoothed to curb turnover
    # 25-day decay window provides significant persistence compared to the previous 10-day window
    final_factor = RANK(raw_signal * RANK(risk_scaler))
    return DECAYLINEAR(final_factor, 25)