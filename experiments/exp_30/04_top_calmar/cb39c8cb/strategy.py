from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract key price and market data for cross-sectional analysis
    adj_c = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate idiosyncratic (beta-residual) returns to focus on stock-specific alpha
    # 250-bar window as per standard practice
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Liquidity-tilt: weight signals by relative turnover to favor liquid names
    # This helps in reducing execution slippage cost
    adv = v.rolling(60).median()
    liquidity_tilt = v / (adv + 1e-9)
    
    # Momentum: smoothed idiosyncratic return component
    momentum = EMA(res_ret, 20) * liquidity_tilt
    
    # Overnight gap reversal: capture microstructure mean reversion
    # Reversing the overnight gap (open/previous close) is a classic alpha mechanism
    prev_c = SHIFT(adj_c, 1)
    overnight_gap = (open_p / prev_c) - 1
    
    # Combine signals with a negative bias for gap reversal
    # Use ZSCORE to normalize before combination to balance signal contributions
    alpha = ZSCORE(momentum) - 0.5 * ZSCORE(overnight_gap)
    
    # Return ZSCORE of the final alpha to ensure normalized cross-sectional distribution
    return ZSCORE(EMA(alpha, 10))