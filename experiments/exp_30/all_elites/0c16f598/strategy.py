from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].groupby(level='begin').first()
    
    # Idiosyncratic returns using a 60-bar window for regime-specific beta adjustment
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Inverted lead-lag: reverse momentum of market shocks to capture short-term microstructure reversal
    lead_lag = -(resi_ret * mkt.shift(1))
    
    # VWAP pressure: institutional execution stress indicator
    intraday_pressure = (c / v.replace(0, 1e-9)) - 1
    
    # Liquidity filter using log-transformed value to handle outliers
    norm_val = ZSCORE(LOG(val + 1))
    norm_ret = ZSCORE(ret.abs())
    liquidity_filter = norm_ret / (norm_val + 1)
    
    # Macro-differentiation: scale by FX trend to reduce style crowding
    fx_trend = usdrub.pct_change(60).reindex(c.index, axis=0)
    
    # Combine components with regime-aware multiplier
    raw_alpha = (resi_ret - intraday_pressure + lead_lag) * liquidity_filter
    alpha_with_macro = raw_alpha.mul(fx_trend, axis=0)
    
    # 120-bar DECAYLINEAR to reduce turnover and stabilize the cross-sectional ranking
    # This addresses high signal turnover identified in lineage metrics
    smoothed_alpha = DECAYLINEAR(alpha_with_macro, 120)
    
    # Return ZSCORE to ensure robust cross-sectional distribution for the book
    return ZSCORE(smoothed_alpha)