from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and market fields for microstructure and residualization
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # VWAP pressure: relative distance of closing price from volume-weighted average
    # Divergence from VWAP captures institutional liquidity pressure and short-term mean reversion
    vwap_pressure = (close - vwap) / vwap
    
    # Use decay-linear smoothing to reduce noise-driven turnover, addressing high signal turnover
    smoothed_pressure = DECAYLINEAR(vwap_pressure, 20)
    
    # Volume-price correlation helps identify if price trends are supported by volume
    # This provides a more robust signal than raw price momentum
    vol_price_corr = TS_CORR(ret, volume, 20)
    
    # Composite factor: pressure and volume-price correlation interact
    # Negative correlation between volume-price supports mean-reverting behavior
    raw_factor = smoothed_pressure - vol_price_corr
    
    # Beta-neutralization: project raw factor onto beta-residual space
    # This aligns the factor with the target BETA-RESIDUAL return to improve B2 metrics
    beta = REGBETA(ret, mkt_ret, 250)
    beta_shift = beta.shift(1)
    
    # Apply beta-neutralization to ensure index exposure does not drive the rank
    residual_factor = raw_factor - beta_shift * mkt_ret
    
    return residual_factor