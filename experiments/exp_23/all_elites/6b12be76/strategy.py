from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, TS_STD, TS_MAX, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # Capture overnight gaps to identify overnight risk-premia signals
    gap = (o / SHIFT(c, 1)) - 1
    
    # Microstructure friction: Close vs VWAP ratio
    liq_pressure = (c / vwap) - 1
    
    # Combine microstructure and overnight gap as the raw signal
    raw_signal = liq_pressure + 0.5 * gap
    
    # Macro-conditioned tilt: Use Brent trend to bias the signal direction
    # This reduces style correlation by conditioning on macro macro-regimes
    brent_trend = (brent / SHIFT(brent, 20)) - 1
    macro_bias = (brent_trend > 0).astype(float) * 2 - 1
    
    # Beta-neutralization: Remove market beta to isolate idiosyncratic alpha
    beta = REGBETA(raw_signal, mkt, 252)
    residual = raw_signal - beta.shift(1) * mkt
    
    # Volatility normalization: Scale by 20-day return volatility
    vol = TS_STD(ret, 20) + 1e-9
    vol_scaled = (residual * macro_bias) / vol
    
    # Apply linear decay to the signal to enforce persistence
    # 10-day window increases responsiveness compared to the previous 20-day choice
    smoothed = DECAYLINEAR(vol_scaled, 10)
    
    # Return the cross-sectional ranking
    return RANK(smoothed)