from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    adj = panel['adj_close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    close = panel['close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Parkinson Volatility: Use H/L range to normalize momentum strength
    # Capture intraday range volatility over a 20-bar rolling window
    parkinson_vol = ((LOG(high) - LOG(low)) ** 2).rolling(20).mean()

    # 2. Momentum calculation with volatility adjustment
    # Normalize returns by the rolling range to capture high-signal-to-noise moves
    ret = adj.pct_change(fill_method=None)
    momentum = EMA(ret, 5) / (parkinson_vol + 1e-9)

    # 3. Microstructure Pressure: VWAP divergence
    # Capture whether the price is trading above or below the volume-weighted average
    vwap_pressure = (close - vwap) / (vwap + 1e-9)

    # 4. Macro Regime Conditioning: Sensitivity to USDRUB trend
    # Multiply combined signals by recent FX correlation to tilt away from unfavorable regimes
    fx_trend = usdrub.pct_change(20).rolling(20).mean()
    
    # Combine momentum and microstructure with macro regime tilt
    # Use EMA(5) for higher responsiveness to fast regimes
    raw_signal = (momentum + vwap_pressure) * fx_trend
    final_signal = RANK(EMA(raw_signal, 5))

    return final_signal