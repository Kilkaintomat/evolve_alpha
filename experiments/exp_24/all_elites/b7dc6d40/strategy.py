from __future__ import annotations
import pandas as pd
from helper import SHIFT, DECAYLINEAR, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Intraday pressure component: measures execution slippage/force
    # Use 1e-12 to avoid division by zero
    intraday_pressure = (close / vwap) - 1.0
    
    # Overnight gap signal: captures price discovery outside trading hours
    overnight_gap = (open_p / prev_close) - 1.0
    
    # Combine microstructure signals with explicit signs to reflect mean reversion
    # Intraday pressure often reverts, while gaps indicate momentum or correction
    raw_alpha = (-intraday_pressure) + overnight_gap
    
    # Volatility normalization: 60-day window reduces noise compared to 20-day
    # Using longer TS_STD provides a more stable scaling denominator for volatility-of-volatility
    vol_norm = 1.0 / (TS_STD(close, 60) + 1e-12)
    
    # Volume-delta ranking: replaces raw difference to handle turnover spikes
    # Cross-sectional ranking ensures stable signal magnitude across the universe
    v_delta = RANK(volume - SHIFT(volume, 1))
    
    # Final signal construction: combine alpha, volatility scale, and volume signal
    # Use DECAYLINEAR(42) to balance signal decay and information horizon
    # 42 days (2 months) allows capture of regimes while avoiding excessive turnover
    signal = raw_alpha * vol_norm * v_delta
    
    return DECAYLINEAR(signal, 42)