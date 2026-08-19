from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Compute idiosyncratic returns using a 60-bar window for faster adaptation to regime shifts
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Cross-sectional lead-lag: correlate idiosyncratic return with lagged market move
    # This captures the diffusion of market shocks into individual stocks
    lead_lag = resi_ret * mkt.shift(1)
    
    # VWAP pressure measures institutional execution stress
    intraday_pressure = (c / v.replace(0, 1e-9)) - 1
    
    # Liquidity filter: ZSCORE components to stabilize the filter influence
    # We use log-transformed value to handle extreme turnover outliers
    norm_val = ZSCORE(LOG(val + 1))
    norm_ret = ZSCORE(ret.abs())
    liquidity_filter = norm_ret / (norm_val + 1)
    
    # Combine idiosyncratic mean reversion with lead-lag and liquidity filter
    raw_alpha = (resi_ret - intraday_pressure + lead_lag) * liquidity_filter
    
    # Apply a 30-bar DECAYLINEAR to balance persistence and responsiveness
    # A shorter window (30) vs parent (120) reduces lag and turnover costs
    smoothed_alpha = DECAYLINEAR(raw_alpha, 30)
    
    # Return ZSCORE to ensure a robust cross-sectional distribution for the book
    return ZSCORE(smoothed_alpha)