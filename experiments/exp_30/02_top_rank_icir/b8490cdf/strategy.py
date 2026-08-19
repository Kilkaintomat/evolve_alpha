from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Beta-neutralization to isolate idiosyncratic alpha using a 250-bar window
    # This removes market-beta noise from the return signal
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - (SHIFT(beta, 1) * mkt)
    
    # Intraday-overnight reversal mechanism: -((Open/Close_prev) + (Close/Open))
    # This captures mean reversion from overnight gaps and intraday moves
    reversal = -((o / SHIFT(c, 1) - 1) + (c / o - 1))
    
    # Amihud-style liquidity conditioning: scale by relative trading cost
    # Using ZSCORE to normalize liquidity filter magnitude
    liq_cost = ZSCORE(abs(ret) / (val + 1e-9))
    
    # Combine the reversal signal with residual returns using additive rank-based logic
    # This avoids the instability of product interactions observed in the parent
    combined_signal = ZSCORE(reversal) + ZSCORE(resid_ret) - ZSCORE(liq_cost)
    
    # Apply 20-bar DECAYLINEAR to enforce a faster information horizon
    # This reduces signal turnover and better reflects short-term microstructure alpha
    smoothed_signal = DECAYLINEAR(combined_signal, 20)
    
    # Final cross-sectional ZSCORE to stabilize relative ranking
    # and ensure robustness for the long-only portfolio construction
    return ZSCORE(smoothed_signal)