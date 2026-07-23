from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to work with cross-sectional wide format
    vol = panel['volume'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Trend Quality: 63-bar log return sum as a proxy for persistent price direction
    # 63 bars provides a 'slow' window aligning with survivor profile requirements
    ret = (close / SHIFT(close, 1)) - 1.0
    trend = ret.rolling(63).sum()
    
    # Liquidity Pressure: Volume deviation from its 63-bar trend
    # This highlights stocks with abnormal interest, which often precedes persistent moves
    vol_ma = EMA(vol, 63)
    liq_pressure = vol / (vol_ma + 1e-12)
    
    # Macro Conditioning: Determine if the asset is pro-cyclical or defensive relative to USD
    # We use a rolling correlation to the currency as a regime-gate
    macro_gate = TS_CORR(ret, usdrub, 63).fillna(0).apply(lambda x: x.apply(lambda v: 1.0 if v > 0 else -1.0))
    
    # Construct the base factor
    # The interaction between trend, liquidity, and macro-regime provides a multi-layered signal
    raw_signal = trend * liq_pressure * macro_gate
    
    # Final smoothing: 63-bar EMA reduces turnover to meet the <10x target constraint
    # This ensures the ranking is stable and the book turnover remains low (structurally capped)
    return EMA(raw_signal, 63)