from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide frames (begin x secid)
    # adj_close is preferred for momentum calculation to avoid dividend noise
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns to isolate idiosyncratic alpha
    # Use 250-bar window as per standard beta estimation requirement
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
    
    # Calculate liquidity-adjusted momentum: momentum weighted by relative turnover
    # This captures the 'liquidity-tilt' mechanism identified as beneficial
    adv = v.rolling(20).median()
    liquidity_tilt = v / (adv + 1e-9)
    
    # Momentum component: 10-bar smoothed residual return
    # Using EMA for smoothing to minimize signal turnover compared to TS_SUM
    momentum = EMA(res_ret, 10) * liquidity_tilt
    
    # Overnight gap reversal: gap between close and open
    # Reversing this captures the short-term microstructure mean-reversion
    overnight_gap = (o / SHIFT(c, 1)) - 1
    
    # Combine mechanisms into a single alpha factor
    # Negating the combination to capture mean-reversion signals in gaps
    raw_alpha = momentum - overnight_gap
    
    # Final smoothing to ensure signal stability and decay horizon improvement
    smoothed_alpha = EMA(raw_alpha, 20)
    
    # Return ZSCORE to provide consistent cross-sectional ranking
    return ZSCORE(smoothed_alpha)