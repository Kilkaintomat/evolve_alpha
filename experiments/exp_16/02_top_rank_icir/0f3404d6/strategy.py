from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_p = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Beta-neutralization core: isolate idiosyncratic return (63-day window)
    # This prevents the factor from simply mapping to market-wide beta
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Mechanism 1: Intraday Idiosyncratic Momentum
    # Rank transforms normalize distributions across diverse assets
    mom_factor = RANK(resid_ret.rolling(60).mean())
    
    # Mechanism 2: Overnight Gap Signal
    # Captures the tendency for overnight information to manifest in the open
    gap_ret = (open_p / close_p.shift(1)) - 1.0
    gap_factor = RANK(gap_ret.rolling(20).mean())
    
    # Mechanism 3: Relative Liquidity Surge
    # Abnormal volume provides a filter for conviction in the momentum trend
    vol_avg = volume.rolling(60).mean()
    liq_factor = RANK(volume / (vol_avg + 1e-12))
    
    # Ensemble the mechanisms into a single cross-sectional rank target
    # Weighting allows balancing the predictive power of different anomalies
    combined_factor = (0.4 * mom_factor) + (0.3 * gap_factor) + (0.3 * liq_factor)
    
    # Apply a 60-day EMA to ensure the signal changes slowly over time.
    # Slow signaling minimizes turnover churn, critical for meeting fitness thresholds.
    return EMA(combined_factor, 60)