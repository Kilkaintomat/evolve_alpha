from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations to allow vectorized computation
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual idiosyncratic returns to isolate alpha
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
    
    # Volume-price interplay: VWAP deviation as a measure of liquidity pressure
    vwap = val / (v + 1e-9)
    price_pressure = (adj_c / vwap) - 1
    
    # 60-bar Parkinson volatility scaler to normalize for intraday noise
    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)
    
    # Amihud-style liquidity impact: return scaled by volume/turnover
    # This filters for liquidity-driven price moves
    liquidity_impact = res_ret / (val.rolling(60).mean() + 1e-9)
    
    # Combined mechanism: idiosyncratic mean reversion filtered by liquidity pressure
    # The signal identifies price deviations that are not supported by volume
    raw_alpha = - (price_pressure * vol_scaler) + liquidity_impact
    
    # Use 60-bar DECAYLINEAR to ensure long-term signal persistence and reduce churn
    # This addresses high signal turnover and style crowding issues
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_alpha)