from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume metrics for microstructure analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Beta-neutralization using a 60-bar window for faster adaptation to regime shifts
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Capture lagging index-stock diffusion via lead-lag correlation mechanism
    # This captures the persistent tendency of stocks to lag market-wide moves
    lead_lag = ret * SHIFT(mkt, 1)
    
    # Microstructure reversal components: overnight gap and VWAP pressure
    overnight_ret = (o / SHIFT(c, 1)) - 1
    intraday_pressure = (c / v.replace(0, 1e-9)) - 1
    
    # Combine idiosyncratic residuals with the lead-lag and pressure signals
    # Reversal signals are additive to capture different microstructure inefficiencies
    raw_alpha = - (resi_ret + lead_lag + overnight_ret + intraday_pressure)
    
    # Apply SIGNEDPOWER to emphasize extreme tail events while keeping signal robust
    # This stabilizes the cross-sectional distribution for the ranker
    powered_alpha = SIGNEDPOWER(raw_alpha, 0.5)
    
    # Apply 30-bar DECAYLINEAR to improve persistence while reducing signal turnover
    # The shorter window keeps the factor responsive to recent microstructure data
    smoothed_alpha = DECAYLINEAR(powered_alpha, 30)
    
    # Return final ZSCORE for consistent cross-sectional ranking
    return ZSCORE(smoothed_alpha)