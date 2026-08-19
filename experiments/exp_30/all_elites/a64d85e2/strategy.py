from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual return to isolate idiosyncratic alpha
    # Using a 60-bar window as per standard market-model estimation
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Residual momentum: 20-bar EMA of idiosyncratic returns
    # EMA smoothing reduces churn compared to simple rolling windows
    res_mom = EMA(res_ret, 20)
    
    # Overnight gap signal: captures mean reversion from closing price to open
    # Reversing this provides a distinct alpha source from intraday residual momentum
    overnight_gap = (open_p / SHIFT(c, 1)) - 1
    
    # Liquidity-weighted volume interplay
    # Dividing by median volume (ADV) helps normalize signal strength across names
    adv = v.rolling(60).median()
    liquidity_weight = v / (adv + 1e-9)
    
    # Final signal construction: combined residual momentum and mean-reverting gap
    # Liquidity scaling penalizes names where the signal is prone to slippage
    alpha = (res_mom - overnight_gap) * liquidity_weight
    
    # Final smoothing with decay to ensure the ranking is stable and low-turnover
    # This addresses the high_turnover_ann issue observed in parent mechanisms
    smoothed_alpha = EMA(alpha, 60)
    
    # Return ZSCORE to provide a robust cross-sectional ranking for the long-only book
    return ZSCORE(smoothed_alpha)