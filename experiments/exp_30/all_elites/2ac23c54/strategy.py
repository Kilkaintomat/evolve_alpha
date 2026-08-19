from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Idiosyncratic component: remove market beta to focus on stock-specific alpha
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Mean reversion component: invert idiosyncratic returns to capture reversal
    # Use 60-bar EMA for a slower, more persistent signal to reduce turnover
    reversion = -EMA(res_ret, 60)
    
    # Liquidity scaling: use rank-transformed turnover to limit sensitivity to outliers
    # This ensures that liquidity weighting is robust across the cross-section
    rank_val = ZSCORE(val.rolling(60).median())
    
    # Parkinson Volatility scaling: normalize signal by volatility
    # High volatility suggests regime instability; we dampen signals accordingly
    parkinson_vol = LOG(h / (l + 1e-9))**2
    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-3)
    
    # Combine components: reversal signal scaled by stable liquidity and volatility metrics
    alpha = reversion * rank_val * vol_scaler
    
    # Final cross-sectional normalization to enforce uniform weight distribution
    return ZSCORE(alpha)