from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculation
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Exogenous FX context
    
    # Calculate beta-residual returns to isolate idiosyncratic alpha
    # Using 250-bar window for stable beta estimation
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
    
    # Macro-regime filter: trend of USDRUB to condition signal
    # If USD is trending up, we adjust the momentum sensitivity
    usd_trend = usdrub.pct_change(20)
    
    # Momentum component: idiosyncratic residual returns
    # Scaled by liquidity tilt (v / median volume) to prioritize liquid names
    adv = v.rolling(60).median()
    liquidity_tilt = RANK(v / (adv + 1e-9))
    momentum = res_ret.rolling(10).mean() * liquidity_tilt
    
    # Overnight gap reversal: gap between close and open
    # Scaled by intraday volatility (high-low) to filter out noise
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    volatility = (h - l) / c
    overnight_gap = (o / SHIFT(c, 1)) - 1
    gap_signal = -overnight_gap * RANK(volatility)
    
    # Combine mechanisms with regime-aware weights
    # Applying dynamic weighting based on macro trend
    regime_factor = 1 + usd_trend
    raw_alpha = momentum + (regime_factor * gap_signal)
    
    # Final cross-sectional normalization to ensure stable ranking
    # Replacing aggressive EMA smoothing with ZSCORE of raw alpha
    return ZSCORE(raw_alpha)