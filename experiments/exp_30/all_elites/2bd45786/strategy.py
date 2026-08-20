from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and volume metrics
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Calculate components of reversal: overnight gap and intraday pressure
    # Overnight gap (log return) captures overnight mean-reversion potential
    prev_c = SHIFT(c, 1)
    overnight_ret = (o / prev_c) - 1
    # Intraday return (log return) as a proxy for intraday price persistence
    intraday_ret = (c / o) - 1

    # Liquidity-conditioned reversal signal
    # Normalize by value/volume to weight by price discovery noise
    # We use (abs(ret)/value) as an Amihud-like proxy for illiquidity friction
    illiquidity_proxy = (ret.abs() / val.replace(0, 1e-6))
    
    # Reversal signal: betting against both overnight and intraday moves,
    # weighted by the illiquidity friction (reversals are stronger when noise is high)
    raw_alpha = -(overnight_ret + intraday_ret) * illiquidity_proxy
    
    # Smoothing: reduce decay window to 15 bars to improve responsiveness
    # This balances execution lag with the need to capture faster intraday microstructure
    smoothed_alpha = DECAYLINEAR(raw_alpha, 15)
    
    # Final cross-sectional normalization to stabilize ranking for the long-only book
    return ZSCORE(smoothed_alpha)