from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and vwap data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate intraday return as a proxy for microstructure pressure
    # Use close vs vwap to detect price extension relative to average trade value
    price_pressure = (close - vwap) / (close + 1e-9)
    
    # Calculate overnight gap as an independent microstructure signal
    # Captures discontinuous events that mean-revert during the day
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / (prev_close + 1e-9)
    
    # Combine signals: weight pressure and gap, then scale by relative volume
    # High relative volume indicates high-conviction liquidity moves
    rel_vol = volume / (TS_MEAN(volume, 60) + 1e-9)
    raw_signal = (price_pressure + gap) * rel_vol
    
    # Normalize by longer 60-day volatility to dampen signal during extreme market stress
    # Using 60-day lookback provides more stability than 20-day
    volatility = TS_STD(close.pct_change(fill_method=None), 60)
    
    # Factor calculation: signal divided by volatility to normalize exposure
    # Add a small epsilon to avoid division by zero
    factor = raw_signal / (volatility + 1e-6)
    
    # Use a significantly larger rolling mean (30 days) to reduce daily churn,
    # lower the turnover penalty, and improve factor autocorrelation towards the target.
    return TS_MEAN(factor, 30)