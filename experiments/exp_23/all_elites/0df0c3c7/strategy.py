from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume metrics
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure component: difference between VWAP and Close normalized by price
    # Indicates if volume-heavy trading is pushing price above or below average
    micro = (vwap - c) / c
    
    # 2. Directional component: turnover-weighted directional count
    # High-volume days carry more informational weight
    up = (c > SHIFT(c, 1)).astype(float) * vol
    dn = (c < SHIFT(c, 1)).astype(float) * vol
    trend = TS_MEAN(up, 40) - TS_MEAN(dn, 40)
    
    # 3. Volatility dampening: ensure signal is scale-neutral across regimes
    # Dividing by realized volatility prevents over-sized bets during crashes
    vol_scale = TS_STD(c.pct_change(), 20) + 1e-6
    
    # Combined signal: microstructure divergence + trend intensity, volatility-adjusted
    # Decay window reduced to 40 for higher responsiveness
    return (trend * 0.7 + micro * 0.3) / vol_scale