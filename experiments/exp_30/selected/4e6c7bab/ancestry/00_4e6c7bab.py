from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA, LOG, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate idiosyncratic returns: market-neutralized
    # Using 250 bars for stability as requested
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Mean-reversion component: negative sign on idiosyncratic trend
    # 10-bar EMA provides faster responsiveness than the previous 40-bar
    mean_rev = -EMA(res_ret, 10)
    
    # Overnight gap signal: captures structural MOEX microstructure
    # Normalized by close price to make it a relative return feature
    gap = (o / c.shift(1)) - 1
    
    # Liquidity scaling: use rank-based turnover to prioritize executable names
    # This reduces signal noise and improves robustness in the cross-section
    liq_scaler = RANK(val.rolling(60).median())
    
    # Combine components: mean-reversion trend + overnight gap reaction
    # Scaled by liquidity to favor highly traded, stable assets
    combined_alpha = (mean_rev + gap) * liq_scaler
    
    # Return ZSCORE to provide consistent, continuous cross-sectional ranking
    return ZSCORE(combined_alpha)