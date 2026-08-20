from __future__ import annotations
import pandas as pd
from helper import TS_SUM, REGBETA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Pressure indicator: high-open gap vs open-low gap (normalized)
    # Captures intraday market sentiment and range-bound microstructure
    pressure = (TS_SUM(h - o, 20) + 1e-9) / (TS_SUM(o - l, 20) + 1e-9)
    
    # VWAP pressure: price dislocation from daily VWAP
    # A low ratio suggests the stock is trading below volume-weighted average (potential support/oversold)
    vwap_pressure = (c - v) / (c + 1e-9)
    
    # Combine signals and rank cross-sectionally to stabilize distribution
    raw_signal = ZSCORE(pressure) + ZSCORE(vwap_pressure)
    
    # Residualize against market return to isolate idiosyncratic alpha
    # This filters out beta-driven movements as requested in insights
    # 250-bar window provides stable beta estimate
    beta = REGBETA(raw_signal, mkt, 250)
    residual_signal = raw_signal - (beta.shift(1) * mkt)
    
    # Return ZSCORE to ensure a consistent range for ranking within the long-only book
    return ZSCORE(residual_signal)