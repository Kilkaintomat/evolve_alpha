from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    op = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residualized daily returns to capture specific alpha
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Amihud-style illiquidity proxy to filter for noise-driven price moves
    # High values indicate price moves with low turnover, often noise
    amihud = (beta_neutral_ret.abs() / (val + 1e-9)).rolling(20).mean()
    
    # Overnight gap signal: captures sentiment dislocations
    overnight_gap = (op / SHIFT(c, 1)) - 1
    
    # Intraday momentum leg: captures persistent intraday trends
    intraday_mom = (c / op) - 1
    
    # Combine: reversal of overnight gap conditioned by illiquidity
    # We emphasize names where sentiment-driven gaps decouple from fundamentals
    raw_signal = -1.0 * overnight_gap / (amihud + 1e-9) + intraday_mom
    
    # Apply DECAYLINEAR smoothing (90 bars) to enforce persistence
    # Optimized to balance responsiveness and signal turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)