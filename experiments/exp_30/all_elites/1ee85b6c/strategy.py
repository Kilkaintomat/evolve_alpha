from __future__ import annotations
import pandas as pd
from helper import EMA, TS_STD, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    vol = panel['volume'].unstack('secid')
    
    # Calculate overnight gap and intraday move components
    gap = (open_p - close_lag) / (close_lag + 1e-9)
    day_move = (close - open_p) / (open_p + 1e-9)
    
    # Use rolling standard deviation for robust volatility normalization
    # This prevents extreme values when intraday movement is near zero
    vol_norm = TS_STD(day_move, 20) + 1e-6
    
    # Calculate liquidity multiplier: current volume vs 20-bar average
    # This ensures signal strength is higher when liquidity is robust
    adv20 = TS_MEAN(vol, 20)
    liq_mult = vol / (adv20 + 1e-9)
    
    # Construct raw alpha: reversal of overnight gap relative to vol-normalized daily move
    # Multiplied by liquidity weight to favor actionable regimes
    raw_signal = -1.0 * (gap / vol_norm) * liq_mult
    
    # Apply significant smoothing (EMA 60) to keep signal turnover low and persistent
    # This matches the insight to extend the information decay horizon
    factor = EMA(raw_signal, 60)
    
    # Use ZSCORE for cross-sectional ranking stability
    return ZSCORE(factor)