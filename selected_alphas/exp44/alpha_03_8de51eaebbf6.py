import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame):
    # 1. Prepare inputs
    close = panel['adj_close'].unstack()
    mkt_ret = panel['mkt_ret'].unstack()
    volume = panel['volume'].unstack()
    ret = panel['ret'].unstack()
    
    # 2. Estimate 1-day (10 bars) Beta to the market index
    # Using a slightly longer window for beta stability, then taking the residual
    beta = REGBETA(ret, mkt_ret, 20)
    # Residual return: current return minus (lagged_beta * market_return)
    # This isolates idiosyncratic price action
    resid_ret = ret - (SHIFT(beta, 1) * mkt_ret)
    
    # 3. Short-term Reversal: Look at cumulative residual returns over the last trading day (10 hours)
    # Stocks that outperformed significantly on an idiosyncratic basis tend to revert
    short_term_move = TS_SUM(resid_ret, 10)
    
    # 4. Volume Confirmation: Is the move 'hollow'? 
    # If price and volume are negatively correlated over the short term, 
    # the move might be a liquidity-driven spike rather than fundamental repricing.
    vol_price_corr = TS_CORR(resid_ret, DELTA(LOG(volume), 1), 10)
    
    # 5. Combine: We want stocks with high cumulative residual returns (to short) 
    # or low cumulative residual returns (to buy), especially when volume/price correlation is weak.
    # Signal: -1 * RANK(short_term_move) 
    # We refine this by dampening moves that have strong volume support.
    
    raw_signal = -1 * ZSCORE(short_term_move) * (1 - ABS(vol_price_corr))
    
    # 6. Final cross-sectional normalization
    # We use ZSCORE to ensure the magnitude is scaled for the portfolio projection
    alpha = ZSCORE(raw_signal)
    
    return alpha