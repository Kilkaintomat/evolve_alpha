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
    
    # Beta-neutralization to isolate idiosyncratic alpha
    # REGBETA provides a robust trailing market-neutral residual
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - (SHIFT(beta, 1) * mkt)
    
    # Intraday-overnight reversal mechanism
    # Capture mean reversion from overnight gaps and intraday moves
    reversal = -((o / SHIFT(c, 1) - 1) + (c / o - 1))
    
    # Amihud-style liquidity conditioning: scale by relative trading cost
    # Using rolling median turnover to normalize potential volatility
    liq_cost = abs(ret) / (val + 1e-9)
    conditioned_signal = reversal * liq_cost
    
    # Combine the reversal signal with residual returns to focus on alpha capture
    # The interaction between liquidity-conditioned reversal and residual alpha
    # helps the model distinguish between noise and structural microstructure friction
    combined_signal = conditioned_signal * resid_ret.rolling(60).mean()
    
    # Apply 60-bar DECAYLINEAR to enforce persistent information horizon
    # This balances signal decay with execution turnover costs
    smoothed_signal = DECAYLINEAR(combined_signal, 60)
    
    # Final cross-sectional ZSCORE to stabilize relative ranking
    # and ensure robustness for the long-only portfolio construction
    return ZSCORE(smoothed_signal)