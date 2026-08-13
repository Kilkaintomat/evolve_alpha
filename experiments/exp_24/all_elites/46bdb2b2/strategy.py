from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume fields for microstructure and residualization
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # VWAP pressure: relative distance of closing price from volume-weighted average
    # Captures institutional liquidity pressure and short-term mean reversion
    vwap_pressure = (close - vwap) / (close + 1e-9)
    
    # Multi-window decay to balance responsiveness with structural stability
    # Using a blend of windows to capture both short and medium-term price discovery
    d20 = DECAYLINEAR(vwap_pressure, 20)
    d60 = DECAYLINEAR(vwap_pressure, 60)
    d120 = DECAYLINEAR(vwap_pressure, 120)
    smoothed_pressure = (d20 + d60 + d120) / 3.0
    
    # ATR-normalized range to capture liquidity-adjusted price discovery
    # Volatility normalization makes this measure more robust than raw correlation
    atr = TS_STD(high - low, 20)
    vol_range = (high - low) / (atr + 1e-9)
    
    # Composite factor: price divergence minus volatility-scaled range
    # This interaction helps identify mean-reverting behavior under stress
    raw_factor = smoothed_pressure - vol_range
    
    # Beta-neutralization using trailing 250-bar OLS window
    # Projecting out beta ensures the final factor isolates idiosyncratic skill
    beta = REGBETA(ret, mkt_ret, 250)
    beta_shift = beta.shift(1)
    
    # Apply beta-neutralization to remove index-tracking component
    residual_factor = raw_factor - (beta_shift * mkt_ret)
    
    # Return the ranked wide factor
    return RANK(residual_factor)