from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # 1. Price divergence (microstructure pressure)
    div = (c - v) / v
    
    # 2. Volume acceleration (liquidity-driven confirmation)
    # Normalizing volume by its own recent EMA to see if turnover is elevated
    vol_accel = vol / EMA(vol, 20)
    
    # 3. Macro/Market Residualization
    # Subtract beta exposure to market and FX to get cleaner stock-specific signal
    beta_mkt = REGBETA(div, mkt, 250)
    beta_fx = REGBETA(div, fx.diff(), 250)
    
    residual_signal = div - (beta_mkt.shift(1) * mkt) - (beta_fx.shift(1) * fx.diff())
    
    # 4. Integrate volume acceleration into signal and smooth with EMA
    # Using EMA to prioritize recent info and reduce turnover penalties
    factor = EMA(residual_signal * vol_accel, 10)
    
    # Rank cross-sectionally
    return RANK(factor)