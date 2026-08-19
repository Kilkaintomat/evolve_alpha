from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate Amihud illiquidity to filter out noise-heavy, low-liquidity price moves
    # Amihud = abs(return) / value_turnover
    amihud = ret.abs() / (val + 1e-6)
    
    # Beta-residualization: compute trailing 250-bar beta for idiosyncratic return
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Idiosyncratic reversal: focus on the negative drift of residual returns
    # Use a rolling min as a proxy for structural weakness
    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
    
    # Combine reversal with liquidity filtering: weight by inverse amihud
    # This ensures names with high liquidity-driven 'noise' are penalized
    raw_signal = idiosyncratic_reversal / (amihud.rolling(60).mean() + 1e-9)
    
    # Apply DECAYLINEAR to enforce persistence while allowing for responsiveness
    # 90-bar window provides better information horizon management than 180 bars
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)